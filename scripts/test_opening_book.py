#!/usr/bin/env python3
"""Integration checks for two strong-solve book_probe builds (4x4 and 6x10).

python scripts/test_opening_book.py --small build4/book_probe --wide build6/book_probe
"""

import argparse
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research/pairing"))
from oracle import Game  # independent, unpruned minimax with explicit four-cell lines


def probe(exe, commands, book=None):
    run = subprocess.run(
        [exe, *([book] if book else [])], check=True, text=True, capture_output=True,
        input="".join(f"{cmd} {history or '-'}\n" for cmd, history in commands), timeout=60,
    )
    rows = [line.split() for line in run.stdout.splitlines()]
    if len(rows) != len(commands):
        raise ValueError(f"unexpected probe output: {run.stdout!r} ({run.stderr})")
    return rows, run.stderr


def database(path, w, h, rows):
    db = sqlite3.connect(path)
    try:
        with db:
            db.execute("CREATE TABLE meta(name TEXT PRIMARY KEY, value TEXT)")
            db.executemany("INSERT INTO meta VALUES (?,?)", [("width", w), ("height", h), ("version", 1)])
            db.execute("""CREATE TABLE candidates(key BLOB PRIMARY KEY, ply INTEGER, score INTEGER,
                       move INTEGER, nodes INTEGER, ns INTEGER)""")
            db.executemany("INSERT INTO candidates VALUES (?,?,?,?,?,?)", rows)
    finally:
        db.close()
    return path


def pack(db, dest, codec, budget=4096, policy="expensive", reach=None):
    subprocess.run(
        [sys.executable, ROOT / "scripts/pack_book.py", db, dest, "--codec", codec,
         "--bytes", str(budget), "--policy", policy, *(["--reach", reach] if reach else [])],
        check=True, stdout=subprocess.PIPE, timeout=30,
    )
    if dest.stat().st_size > budget:
        raise ValueError("serialized book exceeds budget")
    return dest


def mirror(history, width):
    return "".join(str(width - 1 - int(c)) for c in history)


def update_checksum(data):
    checksum = 2166136261
    for byte in data[24:]:
        checksum = ((checksum ^ byte) * 16777619) & 0xffffffff
    data[20:24] = checksum.to_bytes(4, "little")


class OpeningBook(unittest.TestCase):
    game = Game(4, 4)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix=".book-test-", dir=ROOT)
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)

    def exact(self, s):
        g = self.game
        a, b = g.replay(s)
        value = g.exact(a, b)
        moves = [col for col, bit in g.moves(a | b)
                 if not g.won(b) and -g.exact(b, a | bit) == value]
        return value, moves or [-1]

    def candidates(self, costs):
        keys, _ = probe(self.small, [("k", s) for s in costs])
        rows = []
        for (s, nodes), (key, mirrored, terminal) in zip(costs.items(), keys):
            self.assertEqual(terminal, "0")
            score, moves = self.exact(s)
            move = 3 - moves[0] if int(mirrored) else moves[0]
            rows.append((bytes.fromhex(key), len(s), score, move, nodes, nodes * 10))
        return rows

    def verify_queries(self, cases, book=None):
        rows, stderr = probe(self.small, [("q", s) for s, _ in cases], book)
        for (s, hit), row in zip(cases, rows):
            score, move, actual_hit, nodes, _, _, _ = row
            with self.subTest(history=s, book=book):
                exact, optimal = self.exact(s)
                self.assertEqual(int(score), exact)
                self.assertIn(int(move), optimal)
                self.assertEqual(int(actual_hit), hit)
                if hit:
                    self.assertEqual(int(nodes), 0, "a root hit must bypass search")
        return stderr

    def test_canonical_equivalence_and_exact_fallback(self):
        left, right = "0200221233101", "0033120022121"
        g = self.game
        a, b = g.replay(left)
        c, d = g.replay(right)
        self.assertEqual(a | b, c | d)
        self.assertNotEqual((a, b), (c, d))
        self.assertNotEqual(g.replay(mirror(left, 4)), (c, d))
        # Every line touching a changed stone already contains both colors
        # among the unchanged stones: no future play can ever win on it.
        for *_, line in g.lines:
            if line & (a ^ c):
                self.assertTrue(line & a & c and line & b & d)
        histories = [left, right, mirror(left, 4), mirror(right, 4)]
        keys, _ = probe(self.small, [("k", s) for s in histories])
        self.assertEqual(len({k for k, _, _ in keys}), 1)
        self.assertNotEqual(keys[0][1], keys[2][1])
        loss = "11223220"
        self.assertLess(self.exact(loss)[0], 0)
        db = database(self.work / "db", 4, 4, self.candidates({left: 4, "010101": 2, loss: 1}))
        cases = [(s, 1) for s in histories + ["010101", "323232", right, loss, mirror(loss, 4)]]
        # Reuse the process/TT for queries, including a terminal win and full draw.
        cases.extend((s, 0) for s in ["", "01", "01", "0101010", "0023321123013102"])
        self.verify_queries([(s, 0) for s, _ in cases])
        for codec in ("flat", "heights"):
            self.verify_queries(cases, pack(db, self.work / codec, codec))

    def test_rejected_files_do_not_change_result(self):
        history = "010101"
        db = database(self.work / "db", 4, 4, self.candidates({history: 1}))
        for codec in ("flat", "heights"):
            book = pack(db, self.work / "good", codec)
            self.verify_queries([(history, 1)], book)
            data = book.read_bytes()
            # Recompute the v1 payload checksum after changing the sole move.
            # This must fail structural validation, not just the checksum.
            bad_move = bytearray(data)
            bad_move[-1] = 4
            update_checksum(bad_move)
            for label, damaged in [("magic", b"BAD!" + data[4:]), ("version", data[:4] + b"\xff" + data[5:]),
                                   ("illegal-move", bad_move), ("truncated", data[:-1]),
                                   ("payload", data[:-1] + bytes([data[-1] ^ 1])),
                                   ("absent", None)]:
                with self.subTest(codec=codec, damage=label):
                    path = self.work / label
                    if damaged is not None:
                        path.write_bytes(damaged)
                    self.assertTrue(self.verify_queries([(history, 0)], path).strip())

    def test_malformed_index_and_key_order(self):
        db = database(self.work / "db", 4, 4, self.candidates({"01": 12, "02": 6}))
        for codec in ("flat", "heights"):
            data = bytearray(pack(db, self.work / "valid", codec).read_bytes())
            offset = 24 if codec == "flat" else 32
            stride = (len(data) - offset) // 2
            duplicate = data[:offset + stride] + data[offset:offset + stride]
            broken = [duplicate, data[:offset] + data[offset + stride:] + data[offset:offset + stride]]
            if codec == "heights":
                bad_count = data.copy()
                bad_count[28:32] = (3).to_bytes(4, "little")
                bad_padding = data.copy()
                bad_padding[offset + stride - 3] |= 0x80
                broken.extend([bad_count, bad_padding])
            for damaged in broken:
                update_checksum(damaged)
                path = self.work / "invalid"
                path.write_bytes(damaged)
                self.assertTrue(self.verify_queries([("01", 0)], path).strip())

    def test_deterministic_selection_and_budget_skip(self):
        # Pay once to open ply 4, skip the next most valuable candidate at
        # another ply (cannot afford its index), and still fill the last slot.
        a, b, c, zero = "0102", "0", "0120", ""
        rows = self.candidates({a: 10000, b: 1000, c: 1, zero: 0})
        db = database(self.work / "db", 4, 4, rows)
        rev = database(self.work / "rev", 4, 4, reversed(rows))
        pair = database(self.work / "pair", 4, 4, [rows[0], rows[2]])
        reach = self.work / "reach.json"
        reach.write_text(json.dumps({rows[1][0].hex(): 100, rows[2][0].hex(): 1}))
        for codec in ("flat", "heights"):
            limit = pack(pair, self.work / "pair.book", codec).stat().st_size
            for policy in ("shallow", "expensive", "weighted"):
                with self.subTest(codec=codec, policy=policy):
                    out = pack(db, self.work / "book", codec, limit, policy, reach)
                    again = pack(rev, self.work / "repacked", codec, limit, policy, reach)
                    self.assertEqual(out.read_bytes(), again.read_bytes())
                    if policy == "expensive":
                        want = {a, c} if codec == "heights" else {a, b}
                    elif policy == "shallow":
                        want = {b} if codec == "heights" else {b, a}
                    else:
                        want = {b} if codec == "heights" else {b, c}
                    self.verify_queries([(s, int(s in want)) for s in (a, b, c, zero)], out)

    def test_full_width_collision(self):
        # Both edge columns have filled sufficiently far for the second
        # key to use bit 65 even after canonical reflection.
        low = "000000000055555555121212"
        high = low + "55"
        keys, _ = probe(self.wide, [("k", s) for s in [low, high]])
        x, y = [int(k, 16) for k, _, _ in keys]
        self.assertEqual((x ^ y) & ((1 << 64) - 1), 0)
        self.assertNotEqual(x >> 64, y >> 64)
        self.assertGreater(y >> 64, 0)
        # Column 1 is an immediate vertical win. No 6x10 search oracle needed.
        score = 1 + (60 - len(high) - 1) // 2
        row = (y.to_bytes(16, "big"), len(high), score, 4 if int(keys[1][1]) else 1, 10, 20)
        db = database(self.work / "db", 6, 10, [row])
        for codec in ("flat", "heights"):
            book = pack(db, self.work / codec, codec)
            cases = [(low, 0, 1), (high, 1, 1), (mirror(high, 6), 1, 4)]
            answers, _ = probe(self.wide, [("q", s) for s, _, _ in cases], book)
            for (s, hit, move), r in zip(cases, answers):
                self.assertEqual(tuple(map(int, r[:3])), (1 + (60 - len(s) - 1) // 2, move, hit))
                if hit:
                    self.assertEqual(int(r[3]), 0)
            self.assertTrue(self.verify_queries([("010101", 0)], book).strip())

    def test_checkpoint_resume_preserves_raw_frontier(self):
        db = self.work / "checkpoint"
        cmd = [sys.executable, ROOT / "scripts/book_workload.py", "generate", db,
               "--probe", self.small, "--seconds", "30", "--ply", "2", "--solves"]
        first = json.loads(subprocess.check_output([*cmd, "2"]))
        self.assertEqual(first["completed"], 2)
        with sqlite3.connect(db) as conn:
            original = conn.execute("SELECT * FROM candidates").fetchall()
        last = json.loads(subprocess.check_output([*cmd, "100"]))
        self.assertEqual(last["reason"], "exhausted")
        histories = [""] + list("0123") + [a + b for a in "0123" for b in "0123"]
        keys, _ = probe(self.small, [("k", s) for s in histories])
        with sqlite3.connect(db) as conn:
            records = {key.hex(): (ply, score, move) for key, ply, score, move in
                       conn.execute("SELECT key,ply,score,move FROM candidates")}
            self.assertEqual(conn.execute("SELECT count(*) FROM frontier WHERE done=1").fetchone()[0], 21)
            self.assertTrue(set(original).issubset(conn.execute("SELECT * FROM candidates")))
        self.assertEqual(set(records), {r[0] for r in keys})
        for history, (key, mirrored, _) in zip(histories, keys):
            ply, score, stored = records[key]
            exact, moves = self.exact(history)
            self.assertEqual((ply, score), (len(history), exact))
            self.assertIn(3 - stored if int(mirrored) else stored, moves)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--small", required=True, type=Path, help="4x4 book_probe executable")
    parser.add_argument("--wide", required=True, type=Path, help="6x10 book_probe executable")
    args = parser.parse_args()
    OpeningBook.small, OpeningBook.wide = args.small.resolve(), args.wide.resolve()
    unittest.main(argv=[sys.argv[0]], verbosity=2)
