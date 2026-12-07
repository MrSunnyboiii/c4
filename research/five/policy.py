"""Scalar five-column policy laboratory; no minimax scores or solver helpers."""
import argparse
import csv
from functools import cache
from itertools import combinations, permutations
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'pairing'))
from oracle import Game


class Reply:
    def __init__(self, g, pairs, order):
        self.g, self.pairs, self.order = g, pairs, order
        h = g.h
        self.mate = {x: y for p in pairs for x, y in (p, p[::-1])}
        members = [[sum(1 << i for i, (*_, m) in enumerate(g.lines) if m & g.cell(x, y))
                    for y in range(h)] for x in range(5)]
        all_lines = (1 << len(g.lines)) - 1

        @cache
        def vulnerable(u):
            bits = 0
            for x in range(5):
                if u[x] == h:
                    continue
                y, v = self.turn(u, x)
                if y is None:
                    return all_lines
                bits |= vulnerable(v) & ~members[y][v[y]-1]
            return bits if min(u) < h else all_lines
        self.vulnerable = vulnerable

    def turn(self, u, x):
        v = list(u)
        v[x] += 1
        y = self.mate.get(x)
        if y is not None and not u[x] and not u[y]:
            pass
        elif v[x] < self.g.h:
            y = x
        else:
            y = next((c for c in self.order if v[c] < self.g.h), None)
        if y is not None:
            v[y] += 1
        return y, tuple(v)

    def survivors(self, a, b):
        g = self.g
        used = a | b
        u = tuple(sum(bool(used & g.cell(x, r)) for r in range(g.h)) for x in range(5))
        bits = self.vulnerable(u)
        for i, (dx, dy, x, r, mask) in enumerate(g.lines):
            if not (bits >> i & 1) or mask & b:
                continue
            if dx and all(
                (s := r+j*dy-1) >= 0 and not a & g.cell(x+j, s)
                and (s or x+j not in self.mate or u[x+j] or u[self.mate[x+j]])
                for j in range(4)
            ):
                continue
            yield i

    def loss(self, hist):
        """Find a legal A win, or exhaust every un-discarded target. Relative colors."""
        g = self.g
        a, b = g.replay(hist)
        used = a | b
        start = tuple(sum(bool(used & g.cell(x,r)) for r in range(g.h)) for x in range(5))
        lines = [m for *_, m in g.lines]
        targets = sum(1 << i for i in self.survivors(a,b))
        visits = 0
        @cache
        def find(a, b, u, targets, left):
            nonlocal visits
            visits += 1
            if not targets or left == 0:
                return None
            for x, r in enumerate(u):
                if r == g.h:
                    continue
                stone = g.cell(x,r)
                aa = a | stone
                if g.won(aa):
                    return str(x)
                y, v = self.turn(u, x)
                if y is None:
                    continue
                bb = b | g.cell(y,v[y]-1)
                if g.won(bb):
                    continue
                nxt = targets & self.vulnerable(v)
                todo = 0
                while nxt:
                    k = nxt & -nxt
                    nxt -= k
                    mask = lines[k.bit_length()-1]
                    if not bb & mask and (mask & ~aa).bit_count() < left:
                        todo |= k
                if todo and (suffix := find(aa,bb,v,todo,left-1)) is not None:
                    return str(x)+str(y)+suffix
            return None
        for depth in range(1, (g.n-len(hist)+1)//2+1):
            suffix = find(a,b,start,targets,depth)
            if suffix is not None:
                find.cache_clear()
                return hist+suffix, visits
            find.cache_clear()
        return None, visits


def matchings(cols):
    yield ()
    for i, p in enumerate(ps := list(combinations(cols, 2))):
        yield (p,)
        for q in ps[i+1:]:
            if not set(p) & set(q):
                yield p, q


def name(pairs):
    return '.'.join(''.join(map(str, pair)) for pair in pairs) or '-'


def parse(labels):
    return tuple(tuple(map(int, p)) for p in labels.split('.') if p != '-')


ROOTS = ('', '0', '1', '2', '3', '4')


def survey(heights):
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow(['height', 'pairs', 'priority', *(s or 'root' for s in ROOTS)])
    for h in heights:
        g = Game(5, h)
        for pairs in matchings(range(5)):
            for order in permutations(range(5)):
                pol = Reply(g, pairs, order)
                out.writerow([h, name(pairs), ''.join(map(str, order)),
                              *(len(list(pol.survivors(*g.replay(hist)))) for hist in ROOTS)])
                pol.vulnerable.cache_clear()


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('heights', nargs='+', type=int)
    survey(p.parse_args().heights)
