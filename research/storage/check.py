"""Verify raw benchmark records, including the shape and values of every child vector."""
import csv
from collections import defaultdict
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pairing"))
from oracle import Game, digit, run_probe


def verify(path):
    rows = list(csv.DictReader(open(path)))
    g = Game(int(rows[0]["w"]), int(rows[0]["h"]))
    fixtures = {}
    for f in Path(f"tst/data/{g.w}x{g.h}").glob("*.txt"):
        fixtures.update((hist, int(v)) for hist, v in (s.split() for s in f.read_text().splitlines()))
    groups = defaultdict(list)
    for r in rows:
        groups[r["rep"], r["arm"], r["history"], r["task"]].append(r)
    references = {}
    verify_moves = {}
    for rep, arm, h, task in groups:
        group = groups[rep, arm, h, task]
        if group[0]["phase"] == "unfinished":
            continue
        a, b = g.replay(h)
        legal = dict(g.moves(a | b))
        children = groups[rep, "OFF", h, "children"]
        if children[0]["phase"] == "unfinished":
            raise ValueError(f"{h}: no completed child reference")
        child = {int(r["phase"][5:]): int(r["score"]) for r in children}
        assert set(child) == legal.keys()
        value = -min(child.values())
        assert h not in fixtures or value == fixtures[h], h
        if g.n - len(h) <= 10:
            assert child == {col: g.exact(b, a | bit) for col, bit in legal.items()}
        if task == "children":
            assert [(r["phase"], int(r["score"])) for r in group] == [
                (f"child{c}", child[c]) for c in sorted(legal)]
        else:
            played = h
            if task == "cold":
                assert [r["phase"] for r in group] == ["cold", "warm"]
            if task == "move":
                assert len(group) == 1 and group[0]["phase"] == "move"
            for i, r in enumerate(group):
                assert int(r["score"]) == value, (h, task, r)
                move = int(r["move"])
                if task in ("turns", "move"):
                    if not i:
                        assert child[move] == -value
                    assert move in legal
                    if g.n - len(h) - i <= 10:
                        assert g.exact(b, a | legal[move]) == -value
                    a, b = b, a | legal[move]
                    played += digit(move)
                    verify_moves[played] = -value
                    legal = dict(g.moves(a | b))
                    value = -value
            if task == "turns":
                assert len(group) == 4 or g.won(b) or (a | b) == g.full
        key = (h, task)
        record = [(r["phase"], int(r["score"])) for r in group]
        assert references.setdefault(key, record) == record
    exe = f"out/storage-{g.w}-{g.h}-{rows[0]['entries']}-OFF/pairing_probe"
    got = run_probe(exe, "verify", list(verify_moves))
    assert len(got) == len(verify_moves)
    for history, _, score, _ in got:
        assert int(score) == verify_moves[history], history
    print(path, len(rows), "rows;", sum(r["phase"] == "unfinished" for r in rows), "unfinished")


for arg in sys.argv[1:]:
    verify(arg)
