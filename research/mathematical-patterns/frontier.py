"""Coordinate proof checker for the variable ceiling. No native bitboard code."""
import argparse
import json
from pathlib import Path
from verify import Game, HERE, verify


def guard(w, h):
    t = h-1
    # Two more rows suffice for every line with members on both sides of t.
    g = Game(w,h+2)
    low = (1 << (w*t))-1
    tests = []
    for dx,dy,x,y,m in g.lines:
        if dx and dy and m & low and m & ~low:
            above = m & ~low
            tops = sum(g.cell(x+i,t-1) for i in range(4) if y+i*dy >= t)
            tests.append((m & low, tops, above >> w))

    def check(a,b,drop):
        # Only actual low stones count, never the virtual token colors.
        for target, tops, supports in tests:
            if drop and not (drop & target):
                continue
            if target & ~a or tops & ~(a|b) or supports & a & low:
                continue
            assert g.won((b & low) | supports), (a,b,drop,target)
    return check


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory",type=Path,nargs="?",default=HERE/"frontier")
    parser.add_argument("--finite-attack", action="store_true")
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("run with assertions enabled")
    if args.finite_attack:
        stream = (args.directory / "5x7-empty.txt").read_text().strip()
        result = verify(5,7,True,"-",stream,low_defense=True)
        print(json.dumps(dict(result,low_defense=True)))
        raise SystemExit
    for h,s in [(5,"0"),(5,"1"),(7,"2")]:
        stream = (args.directory / f"5x{h}-{s}.txt").read_text().strip()
        print(json.dumps(verify(5,h,False,s,stream,frontier=guard(5,h))),flush=True)
