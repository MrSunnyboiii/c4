"""Compare returned scores and optimal move sets with plain coordinate minimax."""
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pairing"))
from oracle import Game, run_probe


def check(h, builds):
    g = Game(5, h)
    sample = g.sample(511183+h, 100, g.n-11)
    prefix = next(s for s, a, b in sample if len(s) == g.n-11 and not g.won(b))
    mirror = "".join(str(4-int(x)) for x in prefix)
    rows = {(a,b): s for p in (prefix, mirror) for s,a,b in g.enumerate(p)}
    outputs = [run_probe(binary, "verify", rows.values()) for binary in builds]
    count = Counter()
    for ((a,b), hist), *results in zip(rows.items(), *outputs, strict=True):
        value = g.exact(a,b)
        opts = set()
        if not g.won(b) and a | b != g.full:
            opts = {x for x,q in g.moves(a|b) if -g.exact(b,a|q) == value}
            assert opts
            count["live"] += 1
            count["tied_optima"] += len(opts) > 1
        count["draw" if not value else "win" if value > 0 else "loss"] += 1
        for result in results:
            s, tag, v, move = result
            assert (s, tag, int(v)) == (hist, "move", value), (result, value)
            assert int(move) in (opts or {-1}), (result, opts)
        count["different_moves"] += len({r[-1] for r in results}) > 1
    print(json.dumps(dict(height=h, prefix=prefix, mirror=mirror, positions=len(rows),
                          binaries=builds, **count)))


if __name__ == "__main__":
    height, *binaries = sys.argv[1:]
    if not binaries:
        raise SystemExit("usage: check.py HEIGHT BASE [CANDIDATE]")
    check(int(height), binaries)
