"""Check actual solver returns (including warm TT move hints) against all child values."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
from build import OUT
from discover import Game
from journal import rows

ROOTS = {"4x4": "", "4x5": "001123", "5x4": "01323", "5x5": "2010011223"}
SHAPES = list(ROOTS) + "4x8 4x10 5x6 5x8 6x6 7x5 7x6 8x5 8x6 9x5 5x12 6x10".split()


def check(shape, mode, mask):
    w, h = map(int, shape.split("x"))
    g = Game(w,h)
    if shape in ROOTS:
        prefix = ROOTS[shape]
        rows = list(g.enumerate(prefix))
        if prefix:
            rows.extend(g.enumerate("".join(str(w-1-int(c)) for c in prefix)))
    else:
        rows = list(g.sample(10007*w+h, 192, g.n-9))
    counts = Counter()
    for start in range(0, len(rows), 4096):
        batch = rows[start:start+4096]
        run = subprocess.run([OUT / f"{shape}-{mode}", "check", str(mask)], check=True,
                             input="".join((s or "-") + "\n" for s, _, _ in batch),
                             text=True, stdout=subprocess.PIPE, timeout=120)
        for (s,a,b), line in zip(batch, run.stdout.splitlines(), strict=True):
            hist, score, move, *tests = line.split(",")
            value = g.exact(a,b)
            assert hist == (s or "-") and int(score) == value, (s, value, line)
            counts["states"] += 1
            if g.won(b) or a | b == g.full:
                assert int(move) == -1 and not tests
                counts["terminal"] += 1
                continue
            moves = {x: -g.exact(b, a|bit) for x, bit in g.moves(a|b)}
            assert moves[int(move)] == value, (s, moves, line)
            counts["tied"] += list(moves.values()).count(value) > 1
            if mode == "master":
                continue
            follow, upper, removed = map(int, tests)
            assert not follow or value <= 0, line
            assert value <= upper, line
            assert max(v for x,v in moves.items() if not removed >> x & 1) == value, line
            counts["brackets"] += follow
            counts["races"] += upper <= 0
            counts["negative"] += upper < 0
            counts["tips"] += removed.bit_count()
    g.exact.cache_clear()
    g.won.cache_clear()
    return dict(shape=shape, mode=mode, mask=mask, **counts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--mode", default="lab")
    parser.add_argument("--mask", type=int, default=15)
    parser.add_argument("shapes", nargs="*", default=SHAPES)
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("run with assertions enabled")
    done = {(r["shape"],r["mode"],r["mask"]) for r in rows(args.output)}
    with args.output.open("a") as f:
        for shape in args.shapes:
            if (shape, args.mode, args.mask) not in done:
                print(json.dumps(check(shape, args.mode, args.mask)), file=f, flush=True)
