"""Aggregate matched medians; check every distinct timed move with the baseline."""
import csv
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median
from bench import SHAPES
from check import Game, probe

root = Path(__file__).parent
for filename in ("timing","ready"):
    with (root / (filename+".csv")).open() as f:
        rows = list(csv.DictReader(f))
    for w,h in SHAPES:
        shape = [r for r in rows if (int(r["w"]),int(r["h"])) == (w,h)]
        print(filename,w,h,"statuses",dict(Counter(r["status"] for r in shape)))
        children = {}
        scores = {}
        runs = defaultdict(list)
        nodes = {}
        for r in shape:
            s = r["history"]
            if r["status"] == "ok":
                v = int(r["score"])
                assert scores.setdefault(s,v) == v
                children[s.strip("-")+r["best"]] = -v
                k = (r["suite"],s,r["build"])
                runs[k].append(int(r["solve_ns"]))
                assert nodes.setdefault(k,int(r["nodes"])) == int(r["nodes"])
        for (s,v),line in zip(children.items(),probe(Game(w,h),"base","verify",children),strict=True):
            history,_,score,_ = line.split(",")
            assert history == s and int(score) == v
        modes = {r["build"] for r in shape}
        for suite in sorted({r["suite"] for r in shape}):
            states = {s for category,s,_ in runs if category == suite and
                      all(len(runs.get((suite,s,m), ())) == 3 for m in modes)}
            for m in sorted(modes):
                print(suite,m,len(states),sum(nodes[suite,s,m] for s in states),
                      round(sum(median(runs[suite,s,m]) for s in states)/1e6,3))

with (root/"counts.csv").open() as f:
    rows = list(csv.DictReader(f))
with (root/"timing.csv").open() as f:
    baseline = {(r["w"],r["h"],r["history"],r["build"]):r["nodes"] for r in csv.DictReader(f)
                if r["rep"] == "0" and r["status"] == "ok"}
for r in rows:
    mode = "base" if r["mode"] == "observe" else "on"
    k = (r["w"],r["h"],r["history"],mode)
    if r["status"] == "ok" and k in baseline:
        assert r["nodes"] == baseline[k], (r,k)
