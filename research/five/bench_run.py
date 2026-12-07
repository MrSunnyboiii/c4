"""Reproduce width-five A/B measurements. All budgets per fresh process."""
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "pairing"))
from oracle import Game  # legal drops / line tests only

BIN = Path("out/five/bench")
BUDGET = 2.5


def call(h, build, mode, history, observe=False):
    env = os.environ.copy()
    env.pop("C4_REPLY_TRACE", None)
    env.pop("C4_OBSERVE_ONLY", None)
    if observe:
        env["C4_OBSERVE_ONLY"] = "1"
    t = time.monotonic()
    try:
        r = subprocess.run(["stdbuf", "-oL", BIN/f"{h}-{build}", mode], check=True,
                           input=history+"\n", text=True, capture_output=True, env=env, timeout=BUDGET)
        status, text = "ok", r.stdout
    except subprocess.TimeoutExpired as e:
        status, text = "unfinished", (e.stdout or b"").decode()
    return status, round(time.monotonic()-t, 6), [line.split(",") for line in text.splitlines()]


def samples(h, length, n):
    g = Game(5, h)
    rng = random.Random(20261207 + 100*h + length)
    seen = set()
    while len(seen) < n:
        a = b = 0
        s = ""
        for _ in range(length):
            choices = [(c, bit) for c, bit in g.moves(a|b) if not g.won(a|bit)]
            if not choices:
                break
            c, bit = rng.choice(choices)
            a, b = b, a|bit
            s += str(c)
        if len(s) == length and s not in seen and not any(
                g.won(side|bit) for _,bit in g.moves(a|b) for side in (a,b)):
            seen.add(s)
            yield s


def screen():
    for h in (5, 6):
        for ply in (5, 8, 11):
            for s in samples(h, ply, 24):
                status, _, rows = call(h, "base", "cold", s)
                yield dict(h=h, s=s, status=status, **(dict(zip(("score","nodes","ns"),
                           map(int, rows[0]))) if rows else {}))


def load(name):
    return [json.loads(l) for l in (HERE/f"bench_{name}.jsonl").read_text().splitlines()]


def cases(h):
    yield "empty", "-"
    for c in "01234":
        yield "child", c
    if h <= 6:
        rows = [r for r in load("screen") if r["h"] == h and r["status"] == "ok"]
        for ply in (5, 8, 11):
            for r in sorted((r for r in rows if len(r["s"]) == ply),
                            key=lambda r: -r["nodes"])[:2]:
                yield "hard", r["s"]
    else:
        for ply in (2*h, 3*h):
            for s in samples(h, ply, 3):
                yield "holdout", s
    yield "late", next(samples(h, 5*h-5, 1))


def timing():
    for h in (5, 6, 7, 8):
        for suite, s in cases(h):
            modes = ["base", "on"] + (["ready"] if suite in ("hard","holdout","late") else [])
            skip = set()
            for rep in range(3):
                for m in modes[rep%len(modes):]+modes[:rep%len(modes)]:
                    if m in skip:
                        continue
                    status, wall, rows = call(h, "on" if m == "ready" else m,
                                              "ready-bench" if m == "ready" else "bench", s)
                    rec = dict(h=h,suite=suite,s=s,build=m,rep=rep,status=status,wall_s=wall)
                    for hist, tag, *nums in rows:
                        assert s == hist
                        nums = list(map(int,nums))
                        if tag in ("cold","warm"):
                            rec[tag] = dict(zip(("score","nodes","ns"),nums))
                        if tag == "move":
                            rec["best"] = nums[1]
                        if tag == "rss_kib":
                            rec[tag] = nums[0]
                    yield rec
                    if status != "ok":
                        skip.add(m)


def profile():
    for h in (5,6,7,8):
        for suite, s in cases(h):
            for observe in (True,False):
                status,wall,rows = call(h,"profile","cold",s,observe)
                nums = [list(map(int,r)) for r in rows]
                yield dict(h=h,s=s,suite=suite,observe=observe,status=status,wall_s=wall,
                           solve=nums[:1],windows=nums[1:])


def memory():
    for h in (5,6,7,8):
        for rep in range(3):
            status, _, rows = call(h,"on","init-local","")
            assert status == "ok"
            for m in ("base","on"):
                with subprocess.Popen(["stdbuf","-oL",BIN/f"{h}-{m}","bench" if m == "base" else "ready-bench"],
                                      stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as proc:
                    proc.stdin.write("0101010\n")  # terminal; initialized and TT touched
                    proc.stdin.flush()
                    for _ in range(4):
                        assert proc.stdout.readline()
                    mem = {k:int(v.split()[0]) for line in Path(f"/proc/{proc.pid}/status").read_text().splitlines()
                           for k,_,v in [line.partition(":")] if k in ("VmRSS","RssAnon")}
                    proc.stdin.close()
                    assert not proc.wait(timeout=BUDGET)
                yield dict(h=h,rep=rep,build=m,bytes=int(rows[0][0]) if m=="on" else 0,
                           init_ns=int(rows[0][1]) if m=="on" else 0,**mem)


def mirror(s):
    return s.translate(str.maketrans("01234","43210"))


def verify():
    # Verify both returned columns against the BASE solve of the reflected
    # child, fresh TT. Baseline/candidate may choose different optimal moves.
    seen = set()
    for r in load("timing"):
        if "best" not in r:
            continue
        h,s,m = r["h"],r["s"],r["best"]
        value = r["cold"]["score"]
        for build,hist,score in [("base",mirror(s),value),("on",mirror(s),value),
                                 ("base",mirror(s.strip("-")+str(m)),-value)]:
            if (h,build,hist,score) in seen:
                continue
            seen.add((h,build,hist,score))
            status,_,rows = call(h,build,"cold",hist)
            if status == "ok":
                assert int(rows[0][0]) == score
            yield dict(h=h,build=build,s=hist,score=score,status=status)


if __name__ == "__main__":
    actions = dict(screen=screen,timing=timing,profile=profile,memory=memory,verify=verify)
    action, = sys.argv[1:]
    with (HERE/f"bench_{action}.jsonl").open("w") as f:
        for record in actions[action]():
            print(json.dumps(record,separators=(",",":")),file=f,flush=True)
