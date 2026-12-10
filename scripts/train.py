"""Train a small decoder-only Transformer to predict the next chess move."""
import json
import math
import random
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F
import yaml

cfg = yaml.safe_load(open("configs/train.yaml"))
D, M, T = cfg["data"], cfg["model"], cfg["train"]

device = "cuda" if torch.cuda.is_available() else "cpu"
PAD, BOS, EOS = 0, 1, 2

# ---------- data ----------
vocab = json.load(open(D["vocab_file"]))
games = []
with open(D["games_file"]) as f:
    for line in f:
        ids = [BOS] + [vocab[m] for m in line.split()] + [EOS]
        games.append(ids[: D["max_len"]])
        if D.get("max_games") and len(games) >= D["max_games"]:
            break

random.seed(0)
random.shuffle(games)
n_val = max(1, int(len(games) * D["val_fraction"]))
val_games, train_games = games[:n_val], games[n_val:]


def batches(data, bs, shuffle):
    idx = list(range(len(data)))
    if shuffle:
        random.shuffle(idx)
    for i in range(0, len(idx), bs):
        chunk = [data[j] for j in idx[i : i + bs]]
        L = max(len(g) for g in chunk)
        x = torch.full((len(chunk), L), PAD, dtype=torch.long)
        for k, g in enumerate(chunk):
            x[k, : len(g)] = torch.tensor(g)
        yield x.to(device)


# ---------- model ----------
class MoveGPT(nn.Module):
    def __init__(self, vocab_size, d_model, n_layers, n_heads, dropout, max_len):
        super().__init__()
        self.tok = nn.Embedding(vocab_size, d_model)
        self.pos = nn.Embedding(max_len, d_model)
        layer = nn.TransformerEncoderLayer(
            d_model, n_heads, 4 * d_model, dropout,
            activation="gelu", batch_first=True, norm_first=True,
        )
        self.blocks = nn.TransformerEncoder(layer, n_layers, enable_nested_tensor=False)
        self.norm = nn.LayerNorm(d_model)
        self.head = nn.Linear(d_model, vocab_size, bias=False)
        self.head.weight = self.tok.weight  # tie input/output embeddings
        nn.init.normal_(self.tok.weight, std=0.02)
        nn.init.normal_(self.pos.weight, std=0.02)

    def forward(self, x):
        L = x.size(1)
        h = self.tok(x) + self.pos(torch.arange(L, device=x.device))
        causal = torch.triu(torch.ones(L, L, dtype=torch.bool, device=x.device), 1)
        h = self.blocks(h, mask=causal)
        return self.head(self.norm(h))


model = MoveGPT(
    len(vocab), M["d_model"], M["n_layers"], M["n_heads"], M["dropout"], D["max_len"]
).to(device)
n_params = sum(p.numel() for p in model.parameters()) / 1e6
print(f"{n_params:.1f}M params | device={device} | train={len(train_games)} val={len(val_games)}")

# ---------- training ----------
opt = torch.optim.AdamW(model.parameters(), lr=T["lr"], weight_decay=0.01)
amp_dtype = torch.bfloat16 if T["dtype"] == "bf16" else torch.float32
use_amp = device == "cuda" and amp_dtype != torch.float32
total = math.ceil(len(train_games) / T["batch_size"]) * T["epochs"]
warmup = max(1, min(200, total // 10))


def lr_at(step):
    if step < warmup:
        return T["lr"] * (step + 1) / warmup
    p = (step - warmup) / max(1, total - warmup)
    return T["lr"] * (0.1 + 0.9 * 0.5 * (1 + math.cos(math.pi * p)))


def run_loss(x):
    with torch.autocast(device, dtype=amp_dtype, enabled=use_amp):
        logits = model(x[:, :-1])
    logits = logits.float()
    target = x[:, 1:]
    loss = F.cross_entropy(
        logits.reshape(-1, logits.size(-1)), target.reshape(-1), ignore_index=PAD
    )
    return loss, logits, target


@torch.no_grad()
def evaluate():
    model.eval()
    tot_loss = tot_correct = tot_n = 0
    for x in batches(val_games, T["batch_size"], False):
        loss, logits, target = run_loss(x)
        mask = target != PAD
        n = mask.sum().item()
        tot_loss += loss.item() * n
        tot_correct += (logits.argmax(-1)[mask] == target[mask]).sum().item()
        tot_n += n
    model.train()
    return tot_loss / tot_n, tot_correct / tot_n


ckpt_dir = Path(T["ckpt_dir"])
ckpt_dir.mkdir(exist_ok=True)
best, step = float("inf"), 0

for epoch in range(T["epochs"]):
    for x in batches(train_games, T["batch_size"], True):
        for g in opt.param_groups:
            g["lr"] = lr_at(step)
        loss, _, _ = run_loss(x)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        step += 1
        if step % T["log_every"] == 0:
            print(f"epoch {epoch + 1} step {step}/{total} loss {loss.item():.3f}", flush=True)

    val_loss, val_acc = evaluate()
    print(f"== epoch {epoch + 1}: val loss {val_loss:.3f} | next-move accuracy {val_acc:.1%}")
    if val_loss < best:
        best = val_loss
        torch.save({"model": model.state_dict(), "config": cfg, "vocab": vocab},
                   ckpt_dir / "best.pt")
        print(f"   saved {ckpt_dir / 'best.pt'}")
