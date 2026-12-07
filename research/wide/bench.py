"""Frozen blind workloads. Run timing without profiling, one fresh process per row."""
import argparse
import csv
import os
import random
import subprocess
import sys
from pathlib import Path
from time import monotonic
from check import Game

SHAPES = [(5,4), (5,5), (4,5), (7,5)]
BUDGET = 3


def cases(g):
    yield "empty", "-"
    yield "opening", str(g.w//2)
    yield "opening", "01"
    rng = random.Random(2026120741 + 10*g.w + g.h)
    for i in range(12):
        length = g.n//3 + i % 6
        while True:
            a = b = 0
            s = ""
            for _ in range(length):
                moves = [(x, bit) for x, bit in g.moves(a|b) if not g.won(a|bit)]
                if not moves:
                    break
                x, bit = rng.choice(moves)
                a, b = b, a | bit
                s += str(x)
            if len(s) == length and not any(g.won(side | bit) for side in (a,b)
                                            for _, bit in g.moves(a|b)):
                yield "play", s
                break


def call(exe, mode, s, shadow=False):
    env = os.environ.copy()
    env.pop("C4_OBSERVE_ONLY", None)
    if shadow:
        env["C4_OBSERVE_ONLY"] = "1"
    start = monotonic()
    try:
        run = subprocess.run(["stdbuf","-oL",exe,mode], text=True, input=s+"\n", capture_output=True,
                             env=env, timeout=BUDGET, check=True)
        return "ok", monotonic()-start, run.stdout.splitlines()
    except subprocess.TimeoutExpired as e:
        return "timeout", monotonic()-start, (e.stdout or b"").decode().splitlines()


def main(action):
    out = csv.writer(sys.stdout, lineterminator="\n")
    if action in ("timing", "ready"):
        out.writerow("w h suite history rep build status process_s score nodes solve_ns best rss_kib".split())
    elif action == "init":
        out.writerow("w h rep table_bytes init_ns".split())
    elif action == "memory":
        out.writerow("w h build rss_kib anon_kib".split())
    else:
        out.writerow("w h suite history mode status nodes ply attempts new_cuts".split())
    for w,h in SHAPES:
        prefix = f"out/wide/{w}-{h}-"
        if action == "memory":
            for mode in ("base","on"):
                command = "ready-bench" if mode == "on" else "bench"
                with subprocess.Popen(["stdbuf","-oL",prefix+mode,command],stdin=subprocess.PIPE,
                                      stdout=subprocess.PIPE,text=True) as proc:
                    proc.stdin.write("0101010\n")  # terminal; TT allocated and cleared, no search
                    proc.stdin.flush()
                    for _ in range(4):
                        assert proc.stdout.readline()
                    rss = {k:int(v.split()[0]) for line in Path(f"/proc/{proc.pid}/status").read_text().splitlines()
                           for k,_,v in [line.partition(":")] if k in ("VmRSS","RssAnon")}
                    out.writerow([w,h,mode,rss["VmRSS"],rss["RssAnon"]])
                    proc.stdin.close()
                    assert proc.wait(timeout=BUDGET) == 0
            continue
        if action == "init":
            for i in range(5):
                status, _, lines = call(prefix+"on", "init-local", "")
                assert status == "ok"
                out.writerow([w,h,i,*lines[0].split(",")])
            continue
        for suite,s in cases(Game(w,h)):
            if action == "ready" and suite != "play":
                continue
            if action == "counts":
                for shadow in (True,False):
                    status, _, lines = call(prefix+"profile","cold",s,shadow)
                    root = [w,h,suite,s,"observe" if shadow else "prune",status]
                    if len(lines) < 2:
                        out.writerow([*root, lines[0].split(",")[1] if lines else "", "",0,0])
                    else:
                        for line in lines[1:]:
                            out.writerow([*root,lines[0].split(",")[1],*line.split(",")])
            else:
                modes = ["base","on"] + (["four"] if w == 4 and action == "timing" else [])
                seen = None
                for i in range(3):
                    for mode in (modes if i % 2 == 0 else reversed(modes)):
                        command = "ready-bench" if action == "ready" and mode == "on" else "bench"
                        status, wall, lines = call(prefix+mode,command,s)
                        rows = {tag:rest for _,tag,*rest in (line.split(",") for line in lines)}
                        score,nodes,ns = rows.get("cold", ["","",""])
                        move = rows.get("move",["",""])[1]
                        if score:
                            assert seen is None or seen == score, (w,h,s,mode,seen,score)
                            seen = score
                        out.writerow([w,h,suite,s,i,mode,status,round(wall,6),score,nodes,ns,move,
                                      *rows.get("rss_kib",[""])])
            sys.stdout.flush()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["timing","ready","counts","init","memory"])
    main(p.parse_args().action)
