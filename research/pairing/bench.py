"""Interleaved matched cold/warm runs; writes one CSV record per measured solve."""

import argparse
import csv
from pathlib import Path
import subprocess
import sys


def cases(w, h, first, openings, other_first, others):
    root = Path("tst/data") / f"{w}x{h}"
    for name, start, count in [("opening_L3", first - 1, openings), ("midgame_L2", other_first - 1, others),
                               ("endgame_L1", other_first - 1, others)]:
        for line in (root / f"{name}.txt").read_text().splitlines()[start:start + count]:
            history, score = line.split()
            yield history, int(score)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("width", type=int)
    p.add_argument("height", type=int)
    p.add_argument("threads", type=int)
    p.add_argument("--entries", type=int, default=4194319)
    p.add_argument("--repeat", type=int, default=3)
    p.add_argument("--budget", type=int, default=60, help="seconds per cold+warm+move check")
    p.add_argument("--modes", nargs="+", default=["off", "on"])
    p.add_argument("--first-opening", type=int, default=1)
    p.add_argument("--openings", type=int, default=3)
    p.add_argument("--first-other", type=int, default=1)
    p.add_argument("--others", type=int, default=1)
    p.add_argument("--positions", type=Path, help="fixed history and score, one pair per line")
    args = p.parse_args()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    buckets = "parity vertical unmatched unchanged tightened cutoff".split()
    extra = ["calls", "cuts", "rule_ns"] + buckets + ["work_" + b for b in buckets]
    extra += ["cap_calls", "cap_cuts", "cap_ns", "retry_calls", "retry_valid", "retry_cuts", "retry_ns"]
    writer.writerow("width height threads rep mode history cache score move nodes ns rss_kib".split() + extra)
    for rep in range(args.repeat):
        workload = (cases(args.width, args.height, args.first_opening, args.openings, args.first_other, args.others)
                    if args.positions is None else
                    ((h, int(s)) for h, s in (line.split() for line in args.positions.read_text().splitlines())))
        for history, expected in workload:
            for mode in (args.modes if rep % 2 == 0 else reversed(args.modes)):
                prefix = [args.width, args.height, args.threads, rep, mode, history]
                exe = f"out/pair-{args.width}-{args.height}-{args.threads}-{mode}-{args.entries}/pairing_probe"
                try:
                    run = subprocess.run([exe, "bench"], input=history + "\n", capture_output=True,
                                         text=True, check=True, timeout=args.budget)
                except subprocess.TimeoutExpired:
                    writer.writerow(prefix + ["unfinished"] + [""] * (5 + len(extra)))
                    sys.stdout.flush()
                    continue
                rows = dict((kind, data) for _, kind, *data in
                            (line.split(",") for line in run.stdout.splitlines()))
                score, move = map(int, rows["move"])
                if score != expected:
                    raise ValueError(f"{history}: expected {expected}, got {score}")
                for cache in ("cold", "warm"):
                    value, nodes, ns, *profile = rows[cache]
                    assert int(value) == expected
                    writer.writerow(prefix + [cache, score, move, nodes, ns, *rows.get("rss_kib", [""])]
                                    + (profile or [""] * len(extra)))
                sys.stdout.flush()
