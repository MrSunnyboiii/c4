#!/usr/bin/env python3
"""Select exact positions from a candidate SQLite database and write a C4OB v1 book."""

import argparse
from collections import Counter
from fractions import Fraction
import heapq
import json
import os
from pathlib import Path
import sqlite3
import struct
import tempfile


HEADER = struct.Struct("<4s8BIII")
INDEX = struct.Struct("<II")
RESULT = struct.Struct("<bB")


def heights_code(key, width, height, ply):
    hbits = height.bit_length()
    offset = width * hbits
    mask = (1 << (height + 1)) - 1
    code = 0
    for col in range(width):
        column = key & mask
        if not column:
            raise ValueError("column missing sentinel")
        h = column.bit_length() - 1
        code |= h << (col * hbits)
        code |= (column ^ (1 << h)) << offset
        offset += h
        key >>= height + 1
    if key or offset != width * hbits + ply:
        raise ValueError("key does not match board or ply")
    return code.to_bytes((offset + 7) // 8, "big")


def load_reach(path, keybytes):
    if path is None:
        return {}
    with path.open(encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("reach file must be a JSON object")
    counts = {}
    for text, count in data.items():
        if type(count) is not int or count < 0:
            raise ValueError("reach counts must be nonnegative integers")
        key = int(text, 16)
        if not 0 <= key < 1 << (8 * keybytes):
            raise ValueError("reach key outside full-width range")
        packed = key.to_bytes(keybytes, "big")
        if packed in counts:
            raise ValueError(f"duplicate reach key: {text}")
        counts[packed] = count
    return counts


def rank_rows(source, db, policy, reach, keybytes, width, height):
    # Write ranked runs to disk; the heap needs only the best remaining row at each ply.
    db.execute("""CREATE TABLE ranked(ply INTEGER, benefit BLOB, key BLOB, result BLOB,
               PRIMARY KEY(ply, benefit DESC, key)) WITHOUT ROWID""")
    plies = set()
    benefit_bytes = (63 + max(reach.values(), default=1).bit_length() + 7) // 8

    def rows():
        query = "SELECT key, ply, score, move, nodes FROM candidates WHERE nodes > 0"
        for key, ply, score, move, nodes in source.execute(query):
            if policy == "weighted" and not reach.get(key):
                continue
            if not isinstance(key, bytes) or len(key) != keybytes:
                raise ValueError("candidate key width does not match dimensions")
            if not 0 <= ply <= width * height or not 0 <= move < width:
                raise ValueError("candidate ply or move outside board")
            value = nodes * reach[key] if policy == "weighted" else nodes
            benefit = (0 if policy == "shallow" else value).to_bytes(benefit_bytes, "big")
            plies.add(ply)
            yield ply, benefit, key, RESULT.pack(score, move)

    db.executemany("INSERT INTO ranked VALUES (?,?,?,?)", rows())
    return plies


def select(db, plies, policy, heights, width, height, keybytes, budget):
    db.execute("""CREATE TABLE selected(grp INTEGER, code BLOB, result BLOB,
               PRIMARY KEY(grp, code)) WITHOUT ROWID""")
    groups = Counter()
    heap = []
    spent = HEADER.size

    def queue(ply, cursor):
        row = cursor.fetchone()
        if row is None:
            return
        benefit, key, result = row
        cost = RESULT.size + ((width * height.bit_length() + ply + 7) // 8 if heights else keybytes)
        if heights and not groups[ply]:
            cost += INDEX.size
        priority = -int.from_bytes(benefit, "big")
        if policy == "weighted":
            priority = Fraction(priority, cost)
        heapq.heappush(heap, (priority, ply, key, cost, result, cursor))

    for ply in plies:
        cursor = db.execute("SELECT benefit,key,result FROM ranked WHERE ply=? ORDER BY benefit DESC,key", (ply,))
        queue(ply, cursor)
    while heap:
        _, ply, key, cost, result, cursor = heapq.heappop(heap)
        if spent + cost > budget:
            # Later rows in this ply would cost exactly as much.
            continue
        code = heights_code(int.from_bytes(key, "big"), width, height, ply) if heights else key
        db.execute("INSERT INTO selected VALUES (?,?,?)", (ply if heights else 0, code, result))
        spent += cost
        groups[ply] += 1
        queue(ply, cursor)
    return spent, groups


def write_book(path, db, width, height, keybytes, heights, groups, size):
    count = sum(groups.values())
    checksum = 2166136261
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        dest = Path(out.name)
    try:
        with dest.open("w+b") as out:
            out.write(bytes(HEADER.size))
            if heights:
                for ply, n in sorted(groups.items()):
                    out.write(INDEX.pack(ply, n))
            for code, result in db.execute("SELECT code,result FROM selected ORDER BY grp,code"):
                out.write(code[::-1] + result)
            if out.tell() != size:
                raise RuntimeError("serialized size differs from selection cost")
            out.seek(HEADER.size)
            while block := out.read(65536):
                for b in block:
                    checksum = ((checksum ^ b) * 16777619) & 0xffffffff
            out.seek(0)
            out.write(HEADER.pack(b"C4OB", 1, width, height, 1, 1, int(heights), keybytes, 0,
                                  count, len(groups) if heights else 0, checksum))
        os.replace(dest, path)
    finally:
        dest.unlink(missing_ok=True)
    return checksum


def pack(args):
    if not HEADER.size <= args.bytes <= 32 << 20:
        raise ValueError(f"budget must be between the {HEADER.size}-byte header and 32 MiB")
    if args.policy == "weighted" and not args.reach:
        raise ValueError("--policy weighted requires --reach")
    if args.output.exists() and any(p and p.samefile(args.output) for p in (args.db, args.reach)):
        raise ValueError("output must not replace an input file")
    source = sqlite3.connect(args.db.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        source.execute("BEGIN")
        meta = dict(source.execute("SELECT name,value FROM meta"))
        width, height = int(meta["width"]), int(meta["height"])
        if str(meta["version"]) != "1" or min(width, height) < 1 or width * (height + 1) > 128:
            raise ValueError("unsupported database version or board dimensions")
        keybytes = 8 if width * (height + 1) <= 64 else 16
        reach = load_reach(args.reach, keybytes) if args.policy == "weighted" else {}
        heights = args.codec == "heights"
        with tempfile.NamedTemporaryFile(dir=args.output.parent) as scratch:
            db = sqlite3.connect(scratch.name)
            try:
                db.execute("PRAGMA journal_mode=OFF")
                plies = rank_rows(source, db, args.policy, reach, keybytes, width, height)
                size, groups = select(db, plies, args.policy, heights, width, height, keybytes, args.bytes)
                checksum = write_book(args.output, db, width, height, keybytes, heights, groups, size)
            finally:
                db.close()
    finally:
        source.close()
    return dict(codec=args.codec, policy=args.policy, entries=sum(groups.values()),
                bytes=size, budget=args.bytes, unused=args.bytes-size,
                index_bytes=INDEX.size * len(groups) if heights else 0, by_ply=groups, checksum=checksum)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples:
  python scripts/pack_book.py candidates.db shallow.book --bytes 65536 --policy shallow --codec flat
  python scripts/pack_book.py candidates.db costly.book --bytes 65536 --policy expensive --codec heights
  python scripts/pack_book.py candidates.db trained.book --bytes 65536 --policy weighted --codec heights --reach train.json

Only positive-node rows are eligible. Shallow orders by ply then numeric canonical key.
Expensive ranks absolute node counts; weighted ranks nodes times training reach per
marginal byte, excluding unreached keys. Ties prefer shallower ply then smaller key.
Costs include the header and each occupied heights group's index. Leftover bytes are
not padded. Statistics are printed as JSON.""")
    parser.add_argument("db", type=Path, help="read-only candidate database")
    parser.add_argument("output", type=Path, help="destination C4OB book")
    parser.add_argument("--bytes", type=int, required=True, help="maximum serialized byte count (at least 24)")
    parser.add_argument("--policy", required=True, choices=("shallow", "expensive", "weighted"))
    parser.add_argument("--codec", required=True, choices=("flat", "heights"))
    parser.add_argument("--reach", type=Path, help="training JSON object: hexadecimal canonical key -> visit count")
    args = parser.parse_args()
    try:
        print(json.dumps(pack(args), sort_keys=True))
    except (ValueError, KeyError, OSError, sqlite3.Error, struct.error) as e:
        parser.exit(1, f"{parser.prog}: {e}\n")


if __name__ == "__main__":
    main()
