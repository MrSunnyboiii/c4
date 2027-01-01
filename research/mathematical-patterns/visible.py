"""Replay visible-pair strategies independently with row-major coordinate segments."""
import argparse
import json
from pathlib import Path
from frontier import Game, HERE, guard
from verify import verify as finite_verify


def finite():
    for h,prefix in [(4,"-"),(4,"2"),(5,"-"),(5,"2"),(6,"0")]:
        name = "empty" if prefix == "-" else prefix
        path = HERE/"visible"/f"finite-{h}-{name}.txt"
        yield finite_verify(5,h,True,prefix,path.read_text().strip())


def verify(prefix, stream, h=9, last_only=False):
    if not __debug__:
        raise RuntimeError("proof replay requires assertions")
    assert 5 <= h <= 10 and len(prefix) == 1+h%2 and all(c in "01234" for c in prefix)
    w = 5
    start = h-2 if last_only else h-3
    game = Game(w,h)
    check = guard(w,h)
    low = (1 << (w*(h-1)))-1
    # All nonvertical lines touching the literal board, clipped to it.
    lines = [m & low for dx,dy,x,y,m in Game(w,h+2).lines if dx and m & low]
    choices = iter(stream)
    seen = set()
    first = {}
    attacks = replies = seals = wins = 0

    def visit(a,b,used):
        nonlocal attacks, replies, seals, wins
        key = a,used
        if key in seen:
            return
        seen.add(key)
        check(a,b,0)
        unsupported = (a << w) | ((1<<w)-1)
        sealed = not any(m & unsupported and not m & b for m in lines)
        seals += sealed
        for x,q in game.moves(used):
            attacks += 1
            attack = a | (q & low)
            assert not game.won(attack), (key,x)
            check(attack,b,q)
            if sealed or (used|q) == game.full:
                continue
            answers = dict(game.moves(used|q))
            if any(game.won(b | (r & low)) for r in answers.values()):
                wins += 1
                continue
            c = int(next(choices))
            replies += 1
            assert c in answers and (not start <= (q.bit_length()-1)//w < h-1 or c == x)
            if used == root:
                first[x] = c
            r = answers[c]
            visit(attack,b | (r & low),used|q|r)

    a,b = game.replay(prefix)
    root = a|b
    visit(a,b,root)
    assert next(choices,None) is None
    game.won.cache_clear()
    return dict(prefix=prefix, follow=start, states=len(seen), attacks=attacks,
                digits=replies, seals=seals, immediate=wins, root_replies=first)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--height",type=int,default=9)
    parser.add_argument("--last-only",action="store_true")
    parser.add_argument("prefix",help="one or two columns; use 'finite' to check the small bases")
    parser.add_argument("path",type=Path,nargs="?")
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("proof replay requires assertions")
    if args.prefix == "finite":
        for result in finite():
            print(json.dumps(result),flush=True)
        raise SystemExit
    name = args.prefix if args.height == 9 else f"{args.height}-{args.prefix}"
    path = args.path or HERE/"visible"/f"{name}.txt"
    print(json.dumps(verify(args.prefix,path.read_text().strip(),args.height,args.last_only)))
