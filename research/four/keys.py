"""Count equality of complete hole families versus actual Position::hash calls."""
import csv
from collections import Counter, defaultdict
from functools import lru_cache, reduce
import os
from operator import or_
import subprocess
import sys
from check import Game, probe, universe
from policy import selected, old_reason


@lru_cache(65536)
def mirror(mask):
    n = mask & 15
    row = ((n & 1) << 3) | ((n & 2) << 1) | ((n & 4) >> 1) | ((n & 8) >> 3)
    return row | (mirror(mask >> 4) << 4) if mask else 0


def analyse(h, search, out):
    g = Game(4, h)
    safe = selected(g)
    lines = [m for *_, m in g.lines]
    def canonical(used, families):
        native = (used, *(tuple(sorted(f)) for f in families))
        reflected = (mirror(used), *(tuple(sorted(mirror(m) for m in f)) for f in families))
        return min(native, reflected)

    @lru_cache(65536)
    def description(a, b):
        used = a | b
        return canonical(used, [set(m & ~used for m in lines if not m & enemy) for enemy in (b, a)])

    if search:
        r = subprocess.run([f"out/four/{h}-profile", "cold"], text=True, input="-\n",
                           capture_output=True, check=True, env=dict(os.environ, FOUR_TRACE="1"))
        rows = ((None, *map(int, s.split(","))) for s in r.stderr.splitlines())
    else:
        sample = sorted(universe(g), key=lambda row: (len(row[0]), row[0]))
        keys = probe(h, "base", "keys", [s for s, _, _ in sample])
        rows = ((*row, int(k)) for row, k in zip(sample, keys))
    groups = defaultdict(lambda: defaultdict(Counter))
    old_keys = defaultdict(set)
    new_hits = Counter()
    coarse = {}
    failures = {}
    first = {}
    reasons = Counter()
    edges = 0
    @lru_cache(65536)
    def why(a, b):
        return old_reason(g, a, b)
    safe = lru_cache(65536)(safe)
    for s, a, b, k in rows:
        used = a | b
        ply = used.bit_count()
        d = description(a, b)
        groups[ply][d][k] += 1
        old_keys[ply].add(k)
        if search:
            reason = why(a, b)
            hit = not reason.endswith("bound") and safe(a, b)
            new_hits[ply] += hit
            reasons[reason, hit] += 1
        elif h == 4 and not g.won(b) and used != g.full:
            s0, k0 = first.setdefault(d, (s, k))
            if k0 != k:
                w = (ply, s0, s, k0, k)
                failures["merge"] = min(failures.get("merge", w), w)
            # Native direction, same side, same nonterminal status. Don't
            # mistake a reflected legal-move bitmap for a counterexample.
            fa, fb = [frozenset(m & ~used for m in lines if not m & e) for e in (b, a)]
            holes = reduce(or_, fa | fb, 0)
            for c, bit in g.moves(used):
                child = canonical(used | bit, [{m for m in fb if not m & bit}, {m & ~bit for m in fa}])
                assert child == description(b, a | bit), (s, c)
                edges += 1
                if not holes & bit and -g.exact(b, a | bit) != g.exact(a, b):
                    w = (ply, s, c, g.exact(a, b), -g.exact(b, a | bit))
                    failures["inert-drop"] = min(failures.get("inert-drop", w), w)
            for name, key, value in [
                ("unions", (used, reduce(or_, fa, 0), reduce(or_, fb, 0)), g.exact(a, b)),
                ("no-heights", (ply % 2, fa, fb), tuple(c for c, _ in g.moves(used))),
            ]:
                old_s, old_value = coarse.setdefault((name, key), (s, value))
                if old_value != value:
                    w = (max(len(old_s), len(s)), old_s, s, old_value, value)
                    failures[name] = min(failures.get(name, w), w)
    for p, ds in sorted(groups.items()):
        incidence = sum(map(len, ds.values()))
        visits = sum(sum(c.values()) for c in ds.values())
        cross = sum(sum(c.values()) - next(iter(c.values())) for c in ds.values())
        out.writerow([h, "cold-hash" if search else "reachable", p, visits, len(old_keys[p]),
                      len(ds), incidence - len(ds), incidence - len(old_keys[p]), cross,
                      new_hits[p] if search else ""])
    if failures:
        print(edges, "checked edges;", failures, file=sys.stderr)
    if reasons:
        print(h, sorted(reasons.items()), file=sys.stderr)


if __name__ == "__main__":
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow("height source ply visits keys descriptions extra_keys split_keys nonfirst_visits new_rule_visits".split())
    for height in (4, 5, 6):
        for actual_search in (False, True):
            analyse(height, actual_search, out)
