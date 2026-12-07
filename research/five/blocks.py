"""Odd-height lower bounds: one singleton and two independently answered pairs."""
from functools import cache
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pairing"))
from oracle import Game


def partitions(c):
    a,b,d,e = [x for x in range(5) if x != c]
    return (((a,b),(d,e)), ((a,d),(b,e)), ((a,e),(b,d)))


def endings(g, cols, cross):
    # Relative to the attacker's next turn. Each block has even initial holes.
    @cache
    def rec(heights):
        if min(heights) == g.h:
            return {0}
        masks = set()
        for i,x in enumerate(cols):
            if heights[i] == g.h:
                continue
            v = list(heights)
            v[i] += 1
            mate = 1-i if len(cols) > 1 else i
            j = mate if (cross and not any(heights)) or v[i] == g.h else i
            assert v[j] < g.h
            v[j] += 1
            masks.update(g.cell(x, heights[i]) | a for a in rec(tuple(v)))
        return masks
    return rec((1,) if len(cols)==1 else (0,0))


def trials(h):
    assert h % 2
    g = Game(5,h)
    segments = [m for *_,m in g.lines]
    # Gravity forces every strict support to be filled before line completion.
    before = {m: sum(g.cell(x,y) for x in range(5) for y in range(h)
                     if any(m & g.cell(x,r) for r in range(y+1,h))) for m in segments}
    print("height,opening,pair1,pair2,cross1,cross2,end_colorings,uncertified_colorings,attacker_win")
    for c in range(3):
        singleton, = endings(g, (c,), False)
        for p,q in partitions(c):
            for f,k in product([False,True], repeat=2):
                n = bad = 0
                for left,right in product(endings(g,p,f),endings(g,q,k)):
                    a = left|right|singleton
                    n += 1
                    bad += any(a&m == m and not g.won(before[m] & ~a) for m in segments)
                @cache
                def attack(a,b):
                    moves = dict(g.moves(a|b))
                    for x,bit in moves.items():
                        aa = a|bit
                        if g.won(aa):
                            return str(x)
                        if x == c:
                            j = c
                        else:
                            pair, cross = (p,f) if x in p else (q,k)
                            mate = next(t for t in pair if t != x)
                            j = mate if (cross and not (a|b) & (g.cell(x,0)|g.cell(mate,0))
                                         or bit == g.cell(x,h-1)) else x
                        bb = b | dict(g.moves(aa|b))[j]
                        if not g.won(bb):
                            suffix = attack(aa,bb)
                            if suffix is not None:
                                return str(x)+str(j)+suffix
                    return None

                witness = attack(*g.replay(str(c))) if bad else None
                print(h,c,''.join(map(str,p)),''.join(map(str,q)),int(f),int(k),n,bad,
                      witness or "nonloss",sep=",",flush=True)
                attack.cache_clear()


if __name__ == "__main__":
    trials(int(sys.argv[1]))
