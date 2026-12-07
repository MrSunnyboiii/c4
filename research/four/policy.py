"""Discover reply policies. Bits identify segments, not cells."""
from functools import cache
from itertools import combinations, permutations
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pairing"))
from oracle import Game


def policy(g, pair, order, *, danger_only=False):
    h = g.h
    members = {(x, y): sum(1 << i for i, (*_, m) in enumerate(g.lines)
                           if m & g.cell(x, y)) for x in range(g.w) for y in range(h)}
    all_lines = (1 << len(g.lines)) - 1

    @cache
    def vulnerable(heights):
        result = 0
        for x in range(g.w):
            if heights[x] == h:
                continue
            after = list(heights)
            after[x] += 1
            if x in pair and all(heights[c] == 0 for c in pair):
                y = next(c for c in pair if c != x)
            elif after[x] < h:
                y = x
            else:
                y = next((c for c in order if after[c] < h), None)
                if y is None:
                    return all_lines
            blocked = members[y, after[y]]
            after[y] += 1
            result |= vulnerable(tuple(after)) & ~blocked
        return result if min(heights) < h else all_lines

    def safe(a, b):
        heights = tuple(sum(bool((a | b) & g.cell(x, y)) for y in range(h)) for x in range(g.w))
        danger = vulnerable(heights)
        for i, (dx, dy, x, y, m) in enumerate(g.lines):
            if not (danger >> i & 1) or m & b:
                continue
            # Future A stones need not have B underneath if the policy crosses
            # on the very first row, or if their support is an old A stone.
            # Cross replies only occur at row 0. A may then get row 1 above
            # its own row-0 stone, so don't use that shadow in a special column.
            if dx and all((r := y + j * dy) > 0 and
                          (b & g.cell(x+j, r-1) or
                           (r > 1 or x+j not in pair or any(heights[c] for c in pair))
                           and not (a | b) & g.cell(x+j, r-1))
                          for j in range(4)):
                continue
            return False
        return True
    return vulnerable if danger_only else safe


def selected(g):
    special = g.h % 2
    even = policy(g, (special, special + 1), (0, 3, 1, 2) if special else range(4))
    odd = policy(g, (), range(4))
    return lambda a, b: (odd if (a | b).bit_count() % 2 else even)(a, b)


def old_reason(g, a, b):
    used = a | b
    odd = used.bit_count() % 2
    name = "cap" if odd else "pairs"
    if (g.capped(a, b) if odd else g.certificate(a, b)) <= 0:
        return name + "-bound"
    heights = [g.h] * 4
    excluded = 0
    moves = list(g.moves(used))
    if odd:
        threats = [i for i in range(g.n) if not used & (1 << i) and g.won(b | (1 << i))]
        if not threats:
            return "no-threat"
        cap = next(((x, y) for x, bit in moves for y in range((bit.bit_length()-1)//4+1, g.h-1)
                    if (g.h-1-y) % 2 and y*4+x in threats), None)
        if cap is None:
            return "no-eligible-cap"
        x, y = cap
        heights[x] = y+1
        excluded = sum(g.cell(x, r) for r in range(y+1, g.h))
    reserved = b | excluded
    for x, bit in moves:
        bottom = (bit.bit_length()-1)//4
        reserved |= sum(g.cell(x, r) for r in range(heights[x]-1, bottom, -2))
    if any(not dx and not reserved & m for dx, _, _, _, m in g.lines):
        return name + "-vertical"
    return name + "-unmatched"


if __name__ == "__main__":
    if sys.argv[1:] == ["roots"]:
        print("height,empty_upper,after_1_upper,after_0_alternate_upper")
        for h in range(4, 12):
            g = Game(4, h)
            chosen = selected(g)
            outside = policy(g, (), (0, 1, 3, 2))
            bounds = (chosen(0, 0), chosen(*g.replay("1")), outside(*g.replay("0")))
            assert bounds[0] and (not h % 2 or all(bounds))
            print(h, *map(int, bounds), sep=",")
        sys.exit(0)
    for h in map(int, sys.argv[1:]):
        g = Game(4, h)
        found = {}
        for pair in [(), *combinations(range(4), 2)]:
            for order in permutations(range(4)):
                safe = policy(g, pair, order)
                for opening in ["", "0", "1", "2", "3"]:
                    if opening not in found and safe(*g.replay(opening)):
                        found[opening] = (pair, order)
                if "" in found and len(found) > 1:
                    break
            if "" in found and len(found) > 1:
                break
        print(h, found, flush=True)
