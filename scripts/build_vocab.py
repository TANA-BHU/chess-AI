"""Build move -> id vocabulary from the filtered games file."""
import json
import sys
from collections import Counter

import yaml

cfg = yaml.safe_load(open("configs/train.yaml"))["data"]

counts = Counter()
with open(cfg["games_file"]) as f:
    for line in f:
        counts.update(line.split())

tokens = ["<pad>", "<bos>", "<eos>"] + sorted(counts)
vocab = {tok: i for i, tok in enumerate(tokens)}

with open(cfg["vocab_file"], "w") as f:
    json.dump(vocab, f)

print(f"{len(vocab)} tokens ({len(counts)} distinct moves)")
print("most common:", [m for m, _ in counts.most_common(5)])

