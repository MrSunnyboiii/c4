"""Independent proof reader: only the chosen B digits, no learner or native bits."""
import argparse
import json
from pathlib import Path
import subprocess
from build import HERE, OUT
from discover import Game

# (width, height, finite-only, histories). '-' is an empty board.
TASKS = [(4,4,True,"-01"), (4,5,True,"-01"), (4,6,True,"-01"),
         (4,7,False,"-01"), (4,8,False,"-01"),
         (5,6,False,"-"), (5,7,False,"01")]


def verify(w, h, finite, prefix, policy, *, frontier=None, low_defense=False):
    game = Game(w,h)
    floor = h if finite else h-2 if frontier else h-5
    low = (1 << ((h if finite and not low_defense else h-1)*w))-1
    choices = iter(policy)
    seen = set()
    first = {}
    replies = 0

    def visit(a,b):
        nonlocal replies
        if (a,b) in seen:
            return
        seen.add((a,b))
        if frontier:
            frontier(a,b,0)
        for x,q in game.moves(a|b):
            attack = a|q
            # Check even top A wins literally. A virtual B win at the
            # ceiling is deliberately not a reason to stop verification.
            assert not game.won(attack), (a,b,x)
            if frontier:
                frontier(attack,b,q)
            if (attack|b) == game.full:
                continue
            y = (q.bit_length()-1)//w
            c = int(next(choices))
            if (a,b) == root:
                first[x] = c
            replies += 1
            answer = b | dict(game.moves(attack|b))[c]
            if not game.won(answer & low):
                assert not (floor <= y < h-1) or c == x, (a,b,x,c)
                visit(attack,answer)

    root = a,b = game.replay("" if prefix == "-" else prefix)
    assert (a|b) >> (floor*w) == 0
    visit(a,b)
    assert next(choices,None) is None
    game.won.cache_clear()
    return dict(w=w, h=h, finite=finite, prefix=prefix, positions=len(seen), replies=replies,
                root_replies=first)


def run(generate):
    OUT.mkdir(parents=True, exist_ok=True)
    for w,h,finite,roots in TASKS:
        exe = OUT / f"lift-{w}x{h}"
        missing = [s for s in roots if not certificate(w,h,s).exists()]
        if generate and missing:
            flags = ["-DFINITE_ONLY"] if finite else []
            subprocess.run(["g++","-std=c++20","-Wall","-O3",f"-DBOARD_WIDTH={w}",
                            f"-DBOARD_HEIGHT={h}",*flags,HERE/"lift.cpp","-o",exe],check=True)
        for s in roots:
            path = certificate(w,h,s)
            if generate and s in missing:
                path.parent.mkdir(exist_ok=True)
                temp = OUT / (path.name + ".part")
                subprocess.run([exe,s,temp],check=True,stdout=subprocess.DEVNULL,timeout=90)
                result = verify(w,h,finite,s,temp.read_text().strip())
                temp.replace(path)
            else:
                result = verify(w,h,finite,s,path.read_text().strip())
            print(json.dumps(result),flush=True)


def certificate(w,h,s):
    return HERE / "certificates" / f"{w}x{h}-{s if s != '-' else 'empty'}.txt"


def opening(height, history):
    """Apply checked certificates to 4xH; no table, solver, or H-dependent allocation."""
    if height < 4 or history not in ("-", "0", "1", "2", "3"):
        raise ValueError("requires H >= 4 and empty or one-drop history")
    h = height if height <= 6 else 8-height%2
    upper = verify(4,h,h <= 6,"-",certificate(4,h,"-").read_text().strip())
    x = 0 if history == "-" else int(history)
    s = str(min(x,3-x))
    verify(4,h,h <= 6,s,certificate(4,h,s).read_text().strip())
    return dict(score=0, move=0 if history == "-" else upper["root_replies"][x], base=h)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--generate",action="store_true",help="synthesize missing policy streams")
    modes.add_argument("--opening",nargs=2,metavar=("HEIGHT","HISTORY"))
    if not __debug__:
        raise RuntimeError("run with assertions enabled")
    args = parser.parse_args()
    if args.opening:
        print(json.dumps(opening(int(args.opening[0]),args.opening[1])))
    else:
        run(args.generate)
