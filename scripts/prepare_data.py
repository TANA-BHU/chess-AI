"""Stream a Lichess .pgn.zst file, keep strong games, write one UCI game per line."""
import io
import sys

import chess.pgn
import zstandard as zstd

MIN_ELO = 2000
MIN_PLIES = 20
MAX_PLIES = 200


def games(path):
    with open(path, "rb") as f:
        reader = zstd.ZstdDecompressor().stream_reader(f)
        text = io.TextIOWrapper(reader, encoding="utf-8")
        while (game := chess.pgn.read_game(text)) is not None:
            yield game


def keep(game):
    h = game.headers
    try:
        if min(int(h["WhiteElo"]), int(h["BlackElo"])) < MIN_ELO:
            return False
    except (KeyError, ValueError):
        return False
    return h.get("Termination") == "Normal" and h.get("Result") in (
        "1-0", "0-1", "1/2-1/2",
    )


def main(src, dst):
    seen = kept = 0
    with open(dst, "w") as out:
        for game in games(src):
            seen += 1
            if not keep(game):
                continue
            moves = [m.uci() for m in game.mainline_moves()]
            if not (MIN_PLIES <= len(moves) <= MAX_PLIES):
                continue
            out.write(" ".join(moves) + "\n")
            kept += 1
            if kept % 1000 == 0:
                print(f"kept {kept} of {seen} games", flush=True)
    print(f"Done: kept {kept} of {seen} games -> {dst}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
