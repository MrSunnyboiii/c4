"""Each cold solve starts a fresh process; includes first-use policy construction."""
import argparse
import csv
import subprocess
import sys
from statistics import median
from time import monotonic


def cases(h):
    yield from ("-", "0", "1", "001123", "00010", "010101", "001010221", "112201020")
    if h >= 7:
        yield from ("312010213", "023123033121", "001123001123")


def summary(path):
    from check import probe
    with open(path) as f:
        rows = list(csv.DictReader(f))
    for h in [4, 5, 6, 7, 8, 10]:
        values = {}
        totals = {}
        children = {}
        for s in cases(h):
            matched = all(r["status"] == "ok" for r in rows
                          if r["height"] == str(h) and r["history"] == s)
            for mode in ("base", "on"):
                group = [r for r in rows if (r["height"], r["history"], r["mode"]) == (str(h), s, mode)]
                assert len(group) == 3
                if not all(r["status"] == "ok" for r in group):
                    print("unfinished", h, s, mode)
                    continue
                for r in group:
                    score = int(r["score"])
                    assert values.setdefault(s, score) == score
                    children[s.strip("-") + r["move"]] = -score
                if not matched:
                    continue
                label = "empty" if s == "-" else "one drop" if len(s) == 1 else "in play"
                t = totals.setdefault((label, mode), [0, 0])
                t[0] += int(median([int(r["nodes"]) for r in group]))
                t[1] += median([int(r["solve_ns"]) for r in group]) / 1e6
        for line, (s, v) in zip(probe(h, "base", "verify", children), children.items()):
            history, _, score, _ = line.split(",")
            assert history == s and int(score) == v
        for label in ("empty", "one drop", "in play"):
            if (label, "base") in totals:
                print(h, label, *(f"{n:,} / {ms:.3f}" for n, ms in
                                  (totals[label, m] for m in ("base", "on"))), sep=" | ")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--profile", action="store_true")
    p.add_argument("--summary", metavar="CSV")
    args = p.parse_args()
    if args.summary:
        summary(args.summary)
        sys.exit(0)
    out = csv.writer(sys.stdout, lineterminator="\n")
    buckets = "parity vertical unmatched unchanged tightened cutoff".split()
    extra = ["calls", "cuts", "pair_ns", *buckets, *["work_"+b for b in buckets],
             "cap_calls", "cap_cuts", "cap_ns"] if args.profile else []
    out.writerow(["height", "history", "rep", "mode", "status", "score", "nodes", "solve_ns",
                  "move", "process_seconds", *extra])
    for h in ([4, 5, 6] if args.profile else [4, 5, 6, 7, 8, 10]):
        for s in cases(h):
            for rep in range(1 if args.profile else 3):
                for mode in (["profile"] if args.profile else
                             ["on", "base"] if rep % 2 else ["base", "on"]):
                    start = monotonic()
                    try:
                        r = subprocess.run(["stdbuf", "-oL", f"out/four/{h}-{mode}", "bench"], text=True,
                                           input=s+"\n", capture_output=True, check=True, timeout=5)
                    except subprocess.TimeoutExpired as e:
                        lines = (e.stdout or b"").decode().splitlines()
                        cold = lines[0].split(",") if lines else None
                        out.writerow([h, s, rep, mode, "move-unfinished" if cold else "unfinished",
                                      *(cold[2:5] if cold else [""]*3), "",
                                      round(monotonic()-start, 6), *(cold[5:] if cold else [""]*len(extra))])
                    else:
                        cold, warm, move, rss = (l.split(",") for l in r.stdout.splitlines())
                        assert cold[1] == "cold" and cold[2] == warm[2] == move[2]
                        out.writerow([h, s, rep, mode, "ok", *cold[2:5], move[3],
                                      round(monotonic()-start, 6), *cold[5:]])
                    sys.stdout.flush()
