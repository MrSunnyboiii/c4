"""Summarize complete repetitions; never average in censored trials."""
import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from build import OUT, HERE
from journal import rows


def summarize(samples):
    by_arm = defaultdict(list)
    scores = {}
    for r in samples:
        if r["status"] != "ok":
            continue
        for p in r["passes"]:
            root = r["shape"], r["history"]
            if scores.setdefault(root,p["score"]) != p["score"]:
                raise ValueError(root)
            key = r["experiment"],r["shape"],r["suite"],r["history"],p["warm"],r["arm"]
            by_arm[key].append(p)
    out = csv.writer(sys.stdout,lineterminator="\n")
    out.writerow("experiment shape suite history warm arm score nodes saved_vs_pair median_ns min_ns max_ns nps init_ns rss_kib".split())
    for key, trials in by_arm.items():
        *identifier, arm = key
        n = trials[0]["nodes"]
        if any(t["nodes"] != n for t in trials):
            raise ValueError(f"nondeterministic nodes {key}")
        if arm == "profile":
            timed = by_arm.get((*identifier,"all"))
            if timed and n != timed[0]["nodes"]:
                raise ValueError(f"profile changed search {key}")
            continue
        if len(trials) != 3:
            raise ValueError(f"incomplete: {key}")
        ns = [t["ns"] for t in trials]
        pair = by_arm.get((*identifier,"pair"))
        saved = pair[0]["nodes"] - n if pair else ""
        out.writerow([*key,trials[0]["score"],n,saved,median(ns),min(ns),max(ns),
                      round(n*1e9/median(ns)),median(t["init_ns"] for t in trials),
                      median(t["rss_kib"] for t in trials)])


def verify(samples, output):
    # Each distinct recommended child gets a fresh, unmodified master search.
    done = {(r["shape"],r["history"],r["move"],r["score"]) for r in rows(output)}
    with output.open("a") as out:
        for r in samples:
            if r["status"] != "ok":
                continue
            for p in r["passes"]:
                shape,s,x,v = r["shape"],r["history"],p["move"],p["score"]
                if (shape,s,x,v) in done:
                    continue
                child = ("" if s == "-" else s) + str(x)
                proc = subprocess.run([OUT / f"{shape}-master","check","0"],input=child+"\n",
                                      stdout=subprocess.PIPE,text=True,check=True,timeout=60)
                hist,score,_ = proc.stdout.strip().split(",")
                if hist != child or int(score) != -v:
                    raise ValueError((shape,s,x,v,proc.stdout))
                print(json.dumps(dict(shape=shape,history=s,move=x,score=v,child=int(score))),
                      file=out,flush=True)
                done.add((shape,s,x,v))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input",type=Path,default=HERE)
    parser.add_argument("--verify",type=Path)
    args = parser.parse_args()
    data = [dict(experiment=name, **r) for name in ("timing", "extension")
            for r in rows(args.input/f"{name}.jsonl")]
    if args.verify:
        verify(data,args.verify)
    else:
        summarize(data)
