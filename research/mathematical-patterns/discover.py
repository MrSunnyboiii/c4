"""Residual game quotients. The oracle enumerates every legal drop, including losing ones."""
import argparse
from collections import Counter
from functools import lru_cache
from itertools import permutations
import json
from pathlib import Path
import sqlite3
import sys
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pairing"))
from oracle import Game


def minimal(edges):
    return tuple(sorted(e for e in edges if not any(d != e and d & e == d for d in edges)))


def implies(f, g):
    return all(any(d & e == d for d in g) for e in f)


def families(game, a, b):
    return tuple(tuple(sorted({m & ~(a | b) for *_, m in game.lines if not m & other}))
                 for other in (b, a))


def quotient(height, cols, fs, bank=0):
    live = 0
    for edges in fs:
        for m in edges:
            live |= m
    active = [x for x, col in enumerate(cols) if any(cell & live for cell in col)]
    bank += sum(len(col) for x, col in enumerate(cols) if x not in active)
    profile = tuple(sorted((len(cols[x]) for x in active), reverse=True))

    def encode(order):
        mapping = tuple((q, 1 << (i * height + j)) for i, x in enumerate(order)
                        for j, q in enumerate(cols[x]))
        return (bank, profile, *(tuple(sorted(transport(m, mapping) for m in family))
                                  for family in fs)), order
    return min(encode(p) for p in permutations(active) if tuple(len(cols[x]) for x in p) == profile)


@lru_cache(None)
def solve(height, code):
    """Exact AND/OR DAG on the quotient; no access to boards or oracle values."""
    bank, capacities, own, other = code
    holes = bank + sum(capacities)
    if 0 in other:
        return -(1 + holes // 2)
    if not capacities:
        return 0
    cols = [tuple(1 << (x * height + y) for y in range(n)) for x, n in enumerate(capacities)]
    values = []
    if bank:
        values.append(-solve(height, (bank - 1, capacities, other, own)))
    for x, col in enumerate(cols):
        q = col[0]
        after = cols.copy()
        after[x] = col[1:]
        fs = (tuple(m for m in other if not m & q), minimal({m & ~q for m in own}))
        child, _ = quotient(height, after, fs, bank)
        values.append(-solve(height, child))
    return max(values)


@lru_cache(32768)
def transport(mask, mapping):
    return sum(bit for index, bit in mapping if mask & index)


def descriptors(g, a, b):
    """Use exact integer sets, never digest equality. Ply is implicit in total capacity."""
    raw = families(g, a, b)
    fs = tuple(map(minimal, raw))
    cols = [tuple(g.cell(x, y) for y in range(g.h) if not (a | b) & g.cell(x, y))
            for x in range(g.w)]

    def enc(order, edges, tokens):
        mapping = tuple((q, 1 << (i * g.h + j)) for i, x in enumerate(order)
                        for j, q in enumerate(cols[x]))
        code = (tokens, tuple(len(cols[x]) for x in order),
                *(tuple(sorted(transport(m, mapping) for m in family)) for family in edges))
        return code, tuple(order)

    def reflected(edges):
        return min(enc(order, edges, 0)[0] for order in (range(g.w), reversed(range(g.w))))

    canonical, order = quotient(g.h, cols, fs)
    return reflected(raw), reflected(fs), canonical, order, fs


def analyse(g, s, a, b):
    full, absorbed, key, order, (own, opp) = descriptors(g, a, b)
    value = g.exact(a, b)
    moves = {x: -g.exact(b, a | bit) for x, bit in g.moves(a | b)}
    bank_values = {v for x, v in moves.items() if x not in order}
    assert len(bank_values) <= 1, s
    signature = (value, *(moves[x] for x in order), *bank_values)
    facts = Counter(states=1, edges=len(moves), pooled=len(moves) - len(order) >= 2,
                    tied=list(moves.values()).count(value) > 1)
    failed = {}
    # Compare the two child games after identifying the leftover ceiling cell.
    tops = {x: bit for x, bit in g.moves(a | b) if bit >> (g.n - g.w)}
    for i, j in permutations(tops, 2):
        u, v = tops[i], tops[j]
        def swap(m):
            return m ^ (u | v) if m & v else m
        attack = implies([m & ~v for m in own], [swap(m & ~u) for m in own])
        defend = implies([swap(m) for m in opp if not m & u], [m for m in opp if not m & v])
        if attack and defend:
            assert moves[i] >= moves[j], (s, i, j, moves)
            facts["dominant"] += 1
            facts["strict"] += moves[i] > moves[j]
        for name, test in (("attack_only", attack), ("defence_only", defend)):
            if test and moves[i] < moves[j]:
                failed.setdefault(name, [s, i, j, moves[i], moves[j]])
    return full, absorbed, key, signature, facts, failed


def discover(db):
    g = Game(4, 4)
    rows = sorted(g.enumerate(""), key=lambda row: (len(row[0]), row[0]))
    assert len(rows) == 161029
    db.execute("CREATE TABLE IF NOT EXISTS batches(start INTEGER PRIMARY KEY, report TEXT)")
    for start in range(0, len(rows), 4096):
        if db.execute("SELECT 1 FROM batches WHERE start=?", (start,)).fetchone():
            continue
        batch = []
        for s, a, b in rows[start:start+4096]:
            if g.won(b) or a | b == g.full:
                batch.append([s, g.exact(a, b)])
            else:
                batch.append([s, *analyse(g, s, a, b)])
        with db:
            db.execute("INSERT INTO batches VALUES (?,?)", (start, json.dumps(batch)))
    counts, failures, first, parity_first = Counter(), {}, {}, {}
    groups = [set() for _ in range(3)]
    start = perf_counter_ns()
    root = solve(g.h, descriptors(g, 0, 0)[2])
    cold_ns = perf_counter_ns() - start
    cold_states = solve.cache_info().misses
    for report, in db.execute("SELECT report FROM batches ORDER BY start"):
        for row in json.loads(report):
            if len(row) == 2:
                counts["terminal"] += 1
                continue
            s, raw, absorbed, key, signature, facts, failed = row
            assert solve(g.h, (key[0], *map(tuple, key[1:]))) == signature[0], s
            counts.update(facts)
            for bucket, code in zip(groups, (raw, absorbed, key)):
                bucket.add(str(code))
            for name, witness in failed.items():
                failures.setdefault(name, witness)
            old_s, old = first.setdefault(str(key), (s, signature))
            assert old == signature, (s, old_s, signature, old)
            parity = (key[0] % 2, *key[1:])
            old_s, old, bank = parity_first.setdefault(str(parity), (s, signature, key[0]))
            if bank != key[0]:
                extra = abs(bank - key[0]) // 2
                change = abs(old[0]) - abs(signature[0])
                assert old[0] * signature[0] > 0 or old[0] == signature[0] == 0
                assert 0 <= (change if bank > key[0] else -change) <= extra
                counts["parity_comparisons"] += 1
                counts["unchanged_score"] += change == 0
            if old[0] != signature[0]:
                failures.setdefault("bank_parity", [old_s, s, old[0], signature[0]])
    print(json.dumps(dict(counts=counts, classes=dict(zip(("full", "absorbed", "pooled"),
                                                         map(len, groups))),
                          parity_classes=len(parity_first), shortest=failures,
                          dag=dict(root=root, cold_states=cold_states, ns=cold_ns)), indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("database", type=Path, help="resumable SQLite cache for this 4x4 experiment")
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("run with assertions enabled")
    discover(sqlite3.connect(args.database))
