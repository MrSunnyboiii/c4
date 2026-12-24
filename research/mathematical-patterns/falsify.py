"""Find minimum-ply witnesses against optimistic bracket and deadline variants."""
import json
from discover import Game


def late_reply(g, a, b):
    empty = g.full ^ (a|b)
    for dx,_,_,_,line in g.lines:
        if line & b:
            continue
        holes = line & empty
        if not dx:
            if holes.bit_count() == 1:
                return False
            continue
        below = (holes >> g.w) & empty
        # Deliberate error: give B even the answer to the final drop.
        if not g.won(b | below | ((holes << g.w) & g.full)):
            return False
    return True


def overcharge(g, a, b):
    if (g.n - (a|b).bit_count()) % 2 or g.certificate(a,b) >= 0:
        return 0
    reserved = b
    for x,q in g.moves(a|b):
        y = (q.bit_length()-1)//g.w
        for r in range(g.h-1,y,-2):
            reserved |= g.cell(x,r)
    return -sum(m & reserved == m for *_,m in g.lines)


def search():
    g = Game(4,4)
    failures = {}
    for s,a,b in sorted(g.enumerate(""),key=lambda r:(len(r[0]),r[0])):
        if g.won(b) or (a|b) == g.full:
            continue
        v = g.exact(a,b)
        if v > 0 and late_reply(g,a,b):
            failures.setdefault("late_reply",[s,0,v])
        if v < 0 and (bound := overcharge(g,a,b)) < v:
            failures.setdefault("overcharge",[s,bound,v])
        if len(failures) == 2:
            break
    return failures


if __name__ == "__main__":
    print(json.dumps(search(),indent=2))
