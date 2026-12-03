"""Summarize observed ordered prefixes; never label or count unsearched siblings as failures."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import json
from pathlib import Path
import sys


def summarize(files, unfinished):
    results = defaultdict(Counter)
    for path in files:
        board, phase = path.name.split("-")[:2]
        if path.name in unfinished:
            with gzip.open(path, "rb") as f:
                data = f.read()
            if data and not data.endswith(b"\n"):
                print(f"Excluding {path.name}: timeout interrupted profile flush", file=sys.stderr)
                continue
        with gzip.open(path, "rt") as f:
            for kind, hist, *r in csv.reader(f):
                if kind == "counts":
                    visited, singles, branches, omitted = map(int, r)
                    for key in ["all", board, (board, phase)]:
                        results[str(key)].update(visited=visited, singles=singles, branches=branches,
                                                 preordering=visited-singles-branches, omitted=omitted)
                    continue
                p, ply, a, b, ea, eb, hint, tt, count, tried, cut, stopped, ns, clock = map(int, r[:14])
                moves = [(int(c), float(s), int(n), int(far), int(t), int(chain), int(work))
                         for c, s, n, far, t, chain, work in (m.split(":") for m in r[14:])]
                assert count == len(moves) and all(m[-1] > 0 for m in moves[:tried])
                assert len({m[0] for m in moves}) == count
                d = Counter(samples=1, ns=ns, clock=clock, moves=count, stopped=stopped)
                if not stopped:
                    work = sum(m[-1] for m in moves[:tried])
                    if cut:
                        c, s, _, _, _, chain, cost = moves[tried-1]
                        d.update(cuts=1, first=int(tried == 1), last=int(tried == count),
                                 prior=work-cost, cutter=cost)
                        d[f"rank{tried}"] += 1
                        for m in moves[:tried-1]:
                            if m[5]: d["forced_prior_work"] += m[-1]
                            for j, name in [(2, "one_above"), (3, "two_above"), (4, "total")]:
                                if m[j] > moves[tried-1][j]:
                                    d[name+"_favored_prior_work"] += m[-1]
                            if m[1] == s: d["tied_prior_work"] += m[-1]
                        for label, flag in [("force", lambda x: x[5] > 0), ("tt", lambda x: x[0] == hint)]:
                            # +2 only; stable among original ties for this descriptive what-if.
                            after = sum(m[-1] for m in moves[:tried-1]
                                        if m[1]+2*flag(m) >= s+2*flag(moves[tried-1]))
                            d[label+"_prior_overtaken"] += work-cost-after
                            d[label+"_cutters"] += flag(moves[tried-1])
                            d[label+"_unknown_promoted"] += sum(
                                m[1]+2*flag(m) > s+2*flag(moves[tried-1]) for m in moves[tried:])
                    else:
                        assert tried == count
                        d.update(exhausted=1, exhausted_work=work)
                keys = ["all", board, (board, phase), ("window", ea, eb),
                        ("surviving_hint", any(m[0] == hint for m in moves))]
                for key in keys: results[str(key)].update(d)
    return results


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("logs", type=Path)
    p.add_argument("--arm", default="*", help="select one profiler in a multi-arm run")
    args = p.parse_args()
    results = args.logs.with_name(args.logs.name.removesuffix("-logs") + ".jsonl")
    unfinished = {f"{r['board']}-{r['phase']}-{r['mode']}-{r['arm']}-{r['rep']}.csv.gz"
                  for r in map(json.loads, results.read_text().splitlines()) if r["status"] == "unfinished"}
    files = sorted(args.logs.glob(f"*-best-{args.arm}-[0-9]*.csv.gz"))
    if not files: p.error("no matching profiles")
    print(json.dumps(summarize(files, unfinished), indent=1))
