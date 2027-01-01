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


def spaced(columns, policy):
    """Check J using actual coordinates and one extra row above the short columns."""
    w, h = 5, 7
    game = Game(w,h)
    taller = Game(w,h+1)
    extended = set(map(int,columns))
    assert all(x+1 not in extended for x in extended)
    tops = {x:game.cell(x,h-1) for x in extended}
    elastic = sum(tops.values())
    extra = sum(taller.cell(x,h) for x in extended)
    crossings = []
    for dx,dy,x,y,m in taller.lines:
        if dx and m & extra and not m & ~(game.full | extra):
            support = (m & extra) >> w
            assert support.bit_count() == 1
            crossings.append((m & game.full, support))

    choices = iter(policy)
    first = {}
    seen = set()
    replies = races = 0

    def visit(a,b,pins):
        nonlocal replies, races
        key = a,b,pins
        if key in seen:
            return
        seen.add(key)
        certain = (b & ~elastic) | pins
        possible = a
        for x,top in tops.items():
            if (a|b) & game.cell(x,h-2) and not pins & top:
                possible |= top

        def check(attack):
            nonlocal races
            assert not game.won(attack), (key,attack)
            for target,support in crossings:
                if b & support and attack & target == target:
                    assert game.won(certain | support), (key,target)
                    races += 1

        check(possible)
        for x,q in game.moves(a|b):
            check(possible | q)
            if (a|q|b) == game.full:
                continue
            c = int(next(choices))
            if not (a|b):
                first[x] = c
            replies += 1
            r = dict(game.moves(a|q|b))[c]
            pinned = pins | (r & elastic) if x == c else pins
            if not game.won(((b|r) & ~elastic) | pinned):
                visit(a|q,b|r,pinned)

    visit(0,0,0)
    assert next(choices,None) is None
    game.won.cache_clear()
    return dict(columns=columns, positions=len(seen), replies=replies,
                race_checks=races, root_replies=first)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory",type=Path,nargs="?",default=HERE/"frontier")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--finite-attack", action="store_true")
    mode.add_argument("--spaced", choices=("024","13"))
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("run with assertions enabled")
    if args.spaced:
        stream = (args.directory / f"5x7-{args.spaced}.txt").read_text().strip()
        print(json.dumps(spaced(args.spaced,stream)))
    elif args.finite_attack:
        stream = (args.directory / "5x7-empty.txt").read_text().strip()
        result = verify(5,7,True,"-",stream,low_defense=True)
        print(json.dumps(dict(result,low_defense=True)))
    else:
        for h,s in [(5,"0"),(5,"1"),(7,"2")]:
            stream = (args.directory / f"5x{h}-{s}.txt").read_text().strip()
            print(json.dumps(verify(5,h,False,s,stream,frontier=guard(5,h))),flush=True)
