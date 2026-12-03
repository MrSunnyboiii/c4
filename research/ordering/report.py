"""Reproduce the preregistered paired summary (raw JSONL may be gzip-compressed)."""
import argparse
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import random
from statistics import mean, median

ARMS = ("base", "candidate")


def load(path):
    with (gzip.open(path, "rt") if path.suffix == ".gz" else path.open()) as f:
        return list(map(json.loads, f))


def aggregates(rows):
    groups = defaultdict(lambda: defaultdict(list))
    for r in rows:
        if r["mode"] == "root": continue
        for kind in ("cold", "trace"):
            turns = r["turns"][:1] if kind == "cold" else r["turns"]
            if not turns or (kind == "trace" and r["status"] != "complete"): continue
            x = [sum(t["solve_"+k]+t["move_"+k] for t in turns) for k in ("nodes", "ns")]
            groups[(r["board"], r["mode"], kind), r["family"]][r["arm"]].append((r["rep"], x))
    reps = {r["rep"] for r in rows}
    strata = defaultdict(dict)
    for (key, family), group in groups.items():
        if any({i for i, _ in group[a]} != reps for a in ARMS): continue
        strata[key][family] = [[median(x[k] for _, x in group[a]) for k in (0, 1)] for a in ARMS]
    return strata


def ratio(cases, metric):
    base, cand = [sum(c[i][metric] for c in cases) for i in (0, 1)]
    return cand/base if base else None


def bootstrap(strata, boards, rows):
    rng = random.Random(238109)
    families = {b: sorted({r["family"] for r in rows if r["board"] == b}) for b in boards}
    out = []
    for _ in range(5000):
        samples = {b: rng.choices(fs, k=len(fs)) for b, fs in families.items()}
        vals = [ratio([cases[f] for f in samples[b] if f in cases], 1)
                for (b, mode, kind), cases in strata.items()]
        if None not in vals: out.append(mean(vals))
    if not out: return None
    out.sort()
    return [out[int(p*(len(out)-1))] for p in (.025, .975)], len(out)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file", type=Path)
    args = p.parse_args()
    rows = load(args.file)
    strata = aggregates(rows)
    boards = sorted({r["board"] for r in rows})
    print("board,workload,cache,paired families,base nodes,candidate nodes,base ms,candidate ms")
    for key, cases in sorted(strata.items()):
        print(",".join([*key, str(len(cases))]+[
            str(round(sum(c[a][k] for c in cases.values())/(1e6 if k else 1), 3))
            for k in (0, 1) for a in (0, 1)]))
    for mode in ("all", "best", "children"):
        for kind in ("both", "cold", "trace"):
            ratios = [[ratio(c.values(), k) for (b, m, s), c in strata.items()
                       if mode in ("all", m) and kind in ("both", s)] for k in (0, 1)]
            print(mode, kind, "node/time ratios", [round(mean(v), 4) if None not in v else None for v in ratios])
    print("time ratio CI, valid resamples:", bootstrap(strata, boards, rows))
    print("unfinished:", Counter((r["board"], r["mode"], r["arm"]) for r in rows if r["status"] != "complete"))
    phase = {(r["board"], r["family"]): r["phase"] for r in rows}
    print("per-family medians: board,phase,family,workload,cache,base nodes,candidate nodes,base ms,candidate ms")
    for (b, mode, kind), cases in sorted(strata.items()):
        for family, ((n0, t0), (n1, t1)) in cases.items():
            print(f"{b},{phase[b,family]},{family},{mode},{kind},{n0},{n1},{t0/1e6:.4f},{t1/1e6:.4f}")
    for arm in ARMS:
        rss = [t["rss_kib"] for r in rows if r["arm"] == arm for t in r["turns"]]
        print(arm, "RSS KiB median/max", median(rss), max(rss))
    for rep in sorted({r["rep"] for r in rows}):
        trial = aggregates([r for r in rows if r["rep"] == rep])
        vals = [ratio([trial[key][f] for f in cases], 1) for key, cases in strata.items()]
        print("paired elapsed ratio, common families, rep", rep, round(mean(vals), 4))
