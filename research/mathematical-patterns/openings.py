"""Check the five-column shortcut against certificate choices; journal native comparisons."""
import argparse
from itertools import product
import json
from pathlib import Path
import subprocess
import time
from bench import run
from build import HERE, OUT
from journal import rows


def certified(h):
    """Read the first two policy decisions, not a minimax table or a solver move."""
    def replies(name, height, prefix):
        records = (json.loads(s) for s in (HERE/name).read_text().splitlines())
        return next(r["root_replies"] for r in records if r["h"] == height and r["prefix"] == prefix)

    if h < 4:
        return {}
    proved = {"-": 2 if h == 4 else 0}
    finite = "visible/finite.jsonl"
    if h <= 5:
        upper = replies(finite,h,"-")
    elif h%2 == 0:
        upper = replies("policies.jsonl",6,"-")
    elif h == 7:
        upper = replies("frontier/finite.jsonl",7,"-")
    else:
        upper = {}
        for name in ("00","12","22"):
            prefix = json.loads((HERE/"visible"/f"{name}.json").read_text())["prefix"]
            upper[prefix[0]] = int(prefix[1])

    if h == 4:
        lower = {"2":replies(finite,4,"2")}
    elif h%2:
        lower = {x:replies("frontier/policies.jsonl",5,x) for x in "01"}
        lower["2"] = replies(finite,5,"2") if h == 5 else replies("frontier/policies.jsonl",7,"2")
    elif h == 6:
        lower = {"0":replies(finite,6,"0")}
    else:
        # M8 has no immediate win or seal at its root, so digit 0 answers attack 0.
        with (HERE/"visible/8-0.txt").open() as f:
            lower = {"0":{"0":int(f.read(1))}}

    for x, moves in lower.items():
        y = str(upper[x])
        z = moves[y]
        proved[x] = int(y)
        proved[x+y] = z
        if x != "2":
            mirror = str(4-int(x))
            proved[mirror] = 4-int(y)
            proved[mirror+str(4-int(y))] = 4-z
    return proved


def check():
    tests = ['#include "five.h"']
    histories = ["-", "", "5", "0-", "12x"]
    histories += ["".join(p) for n in range(1,4) for p in product("01234",repeat=n)]
    count = 0
    for h in [*range(3,14),10**6,10**6+1]:
        moves = certified(h)
        for s in histories:
            expected = moves.get(s,"std::nullopt")
            tests.append(f'static_assert(five_draw({h},"{s}") == {expected});')
        if not 4 <= h <= 8:
            continue
        # Full solver values including the proposed children. Do not compare tied columns.
        cases = sorted(set(moves) | {("" if s == "-" else s)+str(x) for s,x in moves.items()})
        p = subprocess.run([OUT/f"5x{h}-master","check","0"],check=True,timeout=120,
                           input="\n".join(cases)+"\n",text=True,stdout=subprocess.PIPE)
        for s,line in zip(cases,p.stdout.splitlines(),strict=True):
            history,score,_ = line.split(",")
            if history != s or int(score) != 0:
                raise ValueError((h,s,line))
            count += 1
    subprocess.run(["g++","-std=c++20","-I",HERE,"-x","c++","-fsyntax-only","-"],
                   input="\n".join(tests),text=True,check=True)
    print(len(tests)-1,"dispatch cases;",count,"native positions including children")


def measure(path):
    done, expired, scores = set(), set(), {}

    def record(r):
        key = r["height"],r["history"]
        arm = (*key,r["arm"])
        done.add((*arm,r["rep"]))
        if r["status"] == "timeout":
            expired.add(arm)
            return
        proof = certified(key[0]).get(key[1])
        for p in r["passes"]:
            if p["score"] != scores.setdefault(key,p["score"]):
                raise ValueError(r)
            if proof is not None and (p["score"] != 0 or
                    (r["arm"] == "five" and (p["nodes"] or p["move"] != proof))):
                raise ValueError(r)

    for r in rows(path):
        record(r)
    cases = [(h,"-") for h in (5,7,8,9,10,12)] + [(7,"1"),(8,"1"),(9,"12")]
    with path.open("a") as f:
        for h,s in cases:
            for rep in range(3):
                arms = ["master","pair","five"]
                for arm in arms[rep:]+arms[:rep]:
                    if (h,s,arm,rep) in done or (h,s,arm) in expired:
                        continue
                    limit = 4 if h >= 10 else 18
                    result = run(f"5x{h}", "master" if arm == "five" else arm, s, limit,
                                 command="five" if arm == "five" else "bench")
                    r = dict(height=h,history=s,arm=arm,rep=rep,limit=limit,**result)
                    record(r)
                    print(json.dumps(r,separators=(",",":")),file=f,flush=True)


def ablate(path):
    """Test the proof search, not dispatch. Use fresh positions one round inside the streams."""
    done = {(r["prefix"],r["rep"],r["arm"]) for r in rows(path)}
    flags = {"plain":["-DKEEP_TOKENS","-DNO_SEAL"], "seal":["-DKEEP_TOKENS"],
             "pool":["-DNO_SEAL"], "both":[]}
    OUT.mkdir(parents=True,exist_ok=True)
    with path.open("a") as f:
        for h,prefixes in [(9,("2200","1200")),(8,("002",))]:
            built = set()
            for s in prefixes:
                for rep in range(3):
                    names = list(flags)
                    for arm in names[rep:]+names[:rep]:
                        if (s,rep,arm) in done:
                            continue
                        exe = OUT/f"visible-{h}-{arm}"
                        if arm not in built:
                            opts = ["-DBOARD_HEIGHT=8","-DLAST_ONLY"] if h == 8 else []
                            subprocess.run(["g++","-O3","-Wall","-Wextra","-Werror","-std=c++20",
                                            *opts,*flags[arm],HERE/"visible.cpp","-o",exe],check=True)
                            built.add(arm)
                        start = time.monotonic_ns()
                        p = subprocess.run([exe,s],check=True,capture_output=True,text=True,timeout=90)
                        elapsed = time.monotonic_ns()-start
                        prefix,ok,visits,probes,seals = p.stdout.strip().split(",")
                        if prefix != s or ok != "1":
                            raise ValueError(p.stdout)
                        r = dict(height=h,prefix=s,rep=rep,arm=arm,visits=int(visits),
                                 probes=int(probes),seals=int(seals),process_ns=elapsed)
                        print(json.dumps(r,separators=(",",":")),file=f,flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--measure",type=Path)
    mode.add_argument("--ablate",type=Path)
    args = parser.parse_args()
    if args.measure:
        measure(args.measure)
    elif args.ablate:
        ablate(args.ablate)
    else:
        check()
