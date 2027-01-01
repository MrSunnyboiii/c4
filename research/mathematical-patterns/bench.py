"""Fresh process per arm. A committed record contains both passes, or an explicit timeout."""
import argparse
import json
from pathlib import Path
import random
import subprocess
import time
from build import OUT
from discover import Game
from journal import rows

SHAPES = "4x8 4x10 5x5 5x6 5x8 6x6 7x5 7x6 8x5 8x6 9x5 5x12".split()
REPLY = {"4x8", "4x10", "5x5", "7x5"}
ARMS = {"master": ("master",0), "pair": ("lab",0), "tips": ("lab",1),
        "follow": ("lab",2), "race": ("lab",4), "debt": ("lab",8),
        "all": ("lab",15), "reply": ("reply",0), "both": ("reply",15),
        "no_follow": ("lab",13)}
FIELDS = "warm score move nodes ns init_ns rss_kib".split()
PROFILE = "hits lookups cutoffs branches".split() + [
    f"{rule}_{metric}" for rule in ("tips","follow","race","debt") for metric in ("calls","cuts","ns")]


def quiet(g, rng, length):
    for _ in range(10000):
        a = b = 0
        s = ""
        for _ in range(length):
            legal = [(x,bit) for x,bit in g.moves(a|b) if not g.won(a|bit)]
            if not legal:
                break
            x, bit = rng.choice(legal)
            s += str(x)
            a, b = b, a|bit
        if len(s) == length and not any(g.won(p|q) for _,q in g.moves(a|b) for p in (a,b)):
            return s
    raise ValueError("no quiet position found")


def cases(shape):
    w,h = map(int,shape.split("x"))
    large = shape in ("5x8","6x6","7x6","8x5","8x6","9x5","5x12")
    yield "empty", "-", 0.65 if large else 3
    if shape == "7x6":
        yield "opening", "640210", 4
    if shape == "9x5":
        yield "opening", "65112110052", 3
    g = Game(w,h)
    rng = random.Random(8173600 + 51*w + h)
    for name, holes in (("middle", min(24,g.n-7)), ("end", 10)):
        yield name, quiet(g,rng,g.n-holes), 2
    g.won.cache_clear()


def run(shape, arm, s, limit, *, command="bench"):
    mode, mask = ("profile",15) if arm == "profile" else ARMS[arm]
    start = time.monotonic()
    try:
        p = subprocess.run([OUT / f"{shape}-{mode}", command, str(mask)], check=True,
                           input=s+"\n", text=True, stdout=subprocess.PIPE, timeout=limit)
    except subprocess.TimeoutExpired:
        return dict(status="timeout", process_s=time.monotonic()-start)
    fields = FIELDS + (PROFILE if mode == "profile" else [])
    passes = [dict(zip(fields, map(int, line.split(",")), strict=True)) for line in p.stdout.splitlines()]
    if [r["warm"] for r in passes] != [0,1]:
        raise ValueError(p.stdout)
    return dict(status="ok", process_s=time.monotonic()-start, passes=passes)


def extension_cases(shape):
    if shape in ("5x8","6x6"):
        yield "empty", "-", 8
    else:
        w,h = map(int,shape.split("x"))
        g = Game(w,h)
        yield "fresh", quiet(g,random.Random(31291+w), 11 if w == 7 else 14), 8
        g.won.cache_clear()


def measure(path, shapes, extension=False):
    done, timeout, scores = set(), set(), {}
    def record(r):
        k = (r["shape"], r["history"], r["arm"])
        done.add((*k,r["rep"]))
        if r["status"] == "timeout":
            timeout.add(k)
        else:
            for row in r["passes"]:
                if row["score"] != scores.setdefault(k[:2], row["score"]):
                    raise ValueError(f"score disagreement: {r}")
    for r in rows(path):
        record(r)
    with path.open("a") as f:
        for shape in shapes:
            for suite, s, limit in (extension_cases if extension else cases)(shape):
                arms = [k for k in ARMS if k != "no_follow"
                        and (k not in ("reply","both") or shape in REPLY)]
                if extension:
                    arms = ["master","pair","no_follow","all"]
                for rep in range(4):
                    order = arms[rep:] + arms[:rep]
                    if rep == 3:
                        order = ["profile"]
                    for arm in (order if rep % 2 == 0 else reversed(order)):
                        k = (shape,s,arm)
                        if k in timeout or (*k,rep) in done:
                            continue
                        r = dict(shape=shape, suite=suite, history=s, arm=arm, rep=rep, limit=limit,
                                 **run(shape,arm,s,limit))
                        print(json.dumps(r,separators=(",",":")), file=f, flush=True)
                        record(r)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--extension",action="store_true")
    parser.add_argument("output", type=Path)
    parser.add_argument("shapes", nargs="*", default=SHAPES)
    args = parser.parse_args()
    measure(args.output, ["5x8","6x6","7x6","9x5"] if args.extension else args.shapes,
            args.extension)
