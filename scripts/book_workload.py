"""Bounded BFS/checkpoint generation, synthetic trace recording and warm-TT replay (POSIX)."""
import argparse
import collections
import hashlib
import json
import math
from pathlib import Path
import random
import select
import sqlite3
import subprocess
import time


class Probe:
    def __init__(self, args, book=None):
        self.deadline = time.monotonic() + args.seconds
        self.proc = subprocess.Popen([args.probe] + ([book] if book else []),
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.proc.kill()
        self.proc.communicate()

    def call(self, cmd, history=""):
        self.proc.stdin.write(f"{cmd} {history or '-'}\n")
        self.proc.stdin.flush()
        if not select.select([self.proc.stdout], [], [], max(0, self.deadline - time.monotonic()))[0]:
            raise TimeoutError("work budget exhausted; current query unfinished")
        line = self.proc.stdout.readline()
        if not line:
            raise RuntimeError("book_probe exited early")
        return line.split()

    def info(self):
        return dict(zip(("width", "height", "threads", "entries", "init_ns", "load_ns",
                         "loaded", "book_memory", "rss_before_kib", "rss_after_kib", "peak_kib"),
                        map(int, self.call("i")), strict=True))


def columns(history, width):
    cols = [[] for _ in range(width)]
    for turn, col in enumerate(history):
        cols[int(col)].append(turn % 2)
    return cols


def raw_key(cols, height):
    # Absolute first-player color bits + sentinel; no reflection or dead-stone merging.
    return sum(((1 << len(c)) | sum((v == 0) << i for i, v in enumerate(c))) << (j * (height + 1))
               for j, c in enumerate(cols))


def generate(args):
    with Probe(args) as p, sqlite3.connect(args.db) as db:
        info = p.info()
        w, h = info["width"], info["height"]
        nbytes = 8 if w * (h + 1) <= 64 else 16
        meta = {k: str(v) for k, v in dict(width=w, height=h, version=1, max_ply=args.ply,
                                           executable_sha256=hashlib.sha256(Path(args.probe).read_bytes()).hexdigest()).items()}
        db.executescript("""
            CREATE TABLE IF NOT EXISTS meta(name TEXT PRIMARY KEY,value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS candidates(key BLOB PRIMARY KEY, ply INTEGER, score INTEGER,
                move INTEGER, nodes INTEGER, ns INTEGER) WITHOUT ROWID;
            CREATE TABLE IF NOT EXISTS frontier(id INTEGER PRIMARY KEY, raw BLOB UNIQUE,
                history TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0);
            CREATE INDEX IF NOT EXISTS pending ON frontier(id) WHERE done=0;
        """)
        saved = dict(db.execute("SELECT * FROM meta"))
        if saved and saved != meta:
            raise ValueError("checkpoint configuration differs; use the original configuration or a new file")
        if not saved:
            with db:
                db.executemany("INSERT INTO meta VALUES (?,?)", meta.items())
                db.execute("INSERT INTO frontier(raw,history) VALUES (?, '')",
                           (raw_key(columns("", w), h).to_bytes(nbytes, "big"),))
        elif not db.execute("SELECT 1 FROM frontier LIMIT 1").fetchone():
            raise ValueError("no BFS frontier in checkpoint; packing snapshots cannot be resumed")
        completed = 0
        reason = "solve limit"
        start = time.monotonic()
        try:
            while completed < args.solves:
                if time.monotonic() >= p.deadline:
                    raise TimeoutError("work budget exhausted")
                row = db.execute("SELECT id,history FROM frontier WHERE done=0 ORDER BY id LIMIT 1").fetchone()
                if not row:
                    reason = "exhausted"
                    break
                ident, history = row
                key, mirrored, terminal = p.call("k", history)
                blob = bytes.fromhex(key)
                with db:
                    if terminal == "0":
                        if not db.execute("SELECT 1 FROM candidates WHERE key=?", (blob,)).fetchone():
                            score, move, _, nodes, ns, checked_key, _ = p.call("c", history)
                            if key != checked_key:
                                raise RuntimeError("candidate identity changed")
                            move = w - 1 - int(move) if mirrored == "1" else int(move)
                            db.execute("INSERT INTO candidates VALUES (?,?,?,?,?,?)",
                                       (blob, len(history), int(score), move, int(nodes), int(ns)))
                            completed += 1
                        if len(history) < args.ply:
                            cols = columns(history, w)
                            for col, stack in enumerate(cols):
                                if len(stack) < h:
                                    stack.append(len(history) % 2)
                                    raw = raw_key(cols, h).to_bytes(nbytes, "big")
                                    stack.pop()
                                    db.execute("INSERT INTO frontier(raw,history) VALUES (?,?) "
                                               "ON CONFLICT(raw) DO NOTHING", (raw, history + str(col)))
                    db.execute("UPDATE frontier SET done=1 WHERE id=?", (ident,))
        except TimeoutError as e:
            reason = str(e)
        n, nodes, ns = db.execute("SELECT count(*),sum(nodes),sum(ns) FROM candidates").fetchone()
        print(json.dumps(dict(reason=reason, completed=completed, wall_s=time.monotonic()-start,
                              checkpoint_rows=n, checkpoint_nodes=nodes, checkpoint_ns=ns)))


def traces(args):
    rng = random.Random(args.seed)
    games, counts = [], collections.Counter()
    with Probe(args) as p:
        info = p.info()
        w, h = info["width"], info["height"]
        for game in range(args.games):
            s = args.prefix
            side = game % 2
            scores = []
            while True:
                key, _, terminal = p.call("k", s)
                if terminal == "1":
                    break
                if len(s) % 2 == side:
                    score, move, *_ = p.call("q", s)
                    scores.append(int(score))
                    counts[key] += 1
                else:
                    legal = [c for c in range(w) if s.count(str(c)) < h]
                    if rng.random() < .30:
                        move = rng.choice(legal)
                    else:
                        # Prefer an immediate win, otherwise favor the center.
                        wins = [c for c in legal if p.call("k", s + str(c))[2] == "1"]
                        move = rng.choices(wins or legal, weights=[w - abs(2*c-w+1)
                                           for c in (wins or legal)])[0]
                s += str(move)
            games.append(dict(history=s, side=side, scores=scores))
        Path(args.output).write_text(json.dumps(dict(width=w, height=h, seed=args.seed,
                                                    start=len(args.prefix), games=games)) + "\n")
        if args.reach:
            Path(args.reach).write_text(json.dumps(counts, sort_keys=True) + "\n")


def replay(args):
    trace = json.loads(Path(args.trace).read_text())
    turns = []
    with Probe(args, args.book) as p:
        info = p.info()
        if args.book and not info["loaded"]:
            raise RuntimeError("benchmark requires an accepted book")
        if (info["width"], info["height"]) != (trace["width"], trace["height"]):
            raise ValueError("trace dimensions differ")
        for _ in range(args.reps):
            for game in trace["games"]:
                p.call("r")
                expected = iter(game["scores"])
                for ply in range(trace["start"], len(game["history"])):
                    if ply % 2 != game["side"]:
                        continue
                    s = game["history"][:ply]
                    score, _, hit, nodes, ns, *_ = p.call("q", s)
                    if int(score) != next(expected):
                        raise RuntimeError("replay score mismatch")
                    turns.append((s, int(hit), int(nodes), int(ns)))
        info["peak_kib"] = p.info()["peak_kib"]
        # Separate pass; do not prewarm a lookup in the timed gameplay pass.
        lookups = {s: int(p.call("l", s)[1]) / 1000 for s in sorted({t[0] for t in turns})}
    times = sorted(t[3] for t in turns)
    by_ply = {}
    profile = {}
    for s, hit, nodes, ns in turns:
        a = by_ply.setdefault(len(s), [0, 0])
        a[0] += hit
        a[1] += 1
        a = profile.setdefault(s, [hit, 0, 0])
        a[1] += nodes
        a[2] += ns
    def mean_lookup(hit):
        values = [lookups[s] for s, found, _, _ in turns if found == hit]
        return sum(values)/len(values) if values else None
    print(json.dumps(dict(**info, bytes=Path(args.book).stat().st_size if args.book else 0,
                          total_ns=sum(times), p95_ns=times[math.ceil(.95 * len(times))-1],
                          hits_queries=by_ply, hit_probe_ns=mean_lookup(1), miss_probe_ns=mean_lookup(0),
                          miss_query_ns=sum(ns for _, hit, _, ns in turns if not hit),
                          nodes=sum(t[2] for t in turns), turn_profile=profile)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    gen = sub.add_parser("generate")
    gen.add_argument("db")
    gen.add_argument("--ply", type=int, required=True)
    gen.add_argument("--solves", type=int, required=True)
    tr = sub.add_parser("traces")
    tr.add_argument("output")
    tr.add_argument("--reach")
    tr.add_argument("--games", type=int, required=True)
    tr.add_argument("--seed", type=int, required=True)
    tr.add_argument("--prefix", default="")
    re = sub.add_parser("replay")
    re.add_argument("trace")
    re.add_argument("--book")
    re.add_argument("--reps", type=int, default=1)
    for cmd in (gen, tr, re):
        cmd.add_argument("--probe", required=True)
        cmd.add_argument("--seconds", type=int, required=True)
    args = parser.parse_args()
    if args.seconds <= 0 or any(getattr(args, k, 1) <= 0 for k in ("solves", "games", "reps")) or getattr(args, "ply", 0) < 0:
        parser.error("budgets and counts must be positive; ply must be nonnegative")
    {"generate": generate, "traces": traces, "replay": replay}[args.action](args)


if __name__ == "__main__":
    main()
