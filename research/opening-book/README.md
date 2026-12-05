# Byte-budgeted root opening books

Baseline `ae8c91bad079a36f50ceceb6376f03597640c13c`. No book is required,
downloaded, or loaded by default. Native callers opt in with
`solver.load_opening_book(path)` and call `solver.score_move(position)`.
`{score, move, hit}` has the existing strong score convention; a terminal or
cancelled solve has no move (`-1`). A rejected load returns false and disables
any previous binary book. The CSV loader, bounded `solve`, recursive search
and TT budget are separate. Load only trusted generated books: validation
detects malformed data, it is not a proof of an author's claimed minimax values.

The web worker's `solve_async` uses the same root path. In a rebuilt WASM
module, an application can explicitly `module.FS.writeFile('/opening.c4ob', bytes)`,
check `solver.load_opening_book('/opening.c4ob')`, then `module.FS.unlink('/opening.c4ob')`
to release the filesystem copy. No WASM startup or gameplay timings are claimed.

## Generate, repack, replay

Linux/POSIX, Python 3.10+, CMake, release C++20. Run from the repository root.
The following is a **bounded full-size experiment recipe**, not a claim that a
single slice fills 32 MiB. The generation limits apply per invocation. Rerun
the same command against the same database for further slices. Disk space for
the raw BFS queue, checkpoint, and packer's temporary SQL sort is outside the
book budget. Keep one generator per database.

```sh
for h in 5 6; do
  b="out/book-7x$h"; d="out/books-7x$h"; mkdir -p "$d"
  cmake -S . -B "$b" -DCMAKE_BUILD_TYPE=Release -DBOARD_WIDTH=7 -DBOARD_HEIGHT="$h" \
    -DNUM_THREADS=1 -DNUM_TABLE_ENTRIES=8388617
  cmake --build "$b" --target book_probe -j2
  python3 scripts/book_workload.py generate "$d/candidates.db" --probe "$b/book_probe" \
    --ply 10 --solves 100000 --seconds 3600
  python3 scripts/book_workload.py traces "$d/train.json" --reach "$d/reach.json" \
    --probe "$b/book_probe" --games 1000 --seed 7103 --seconds 21600
  python3 scripts/compare_books.py "$d" --probe "$b/book_probe" \
    --games 32 --reps 3 --seed 8209 --seconds 7200
done
```

`compare_books.py` builds both representations under **each** ceiling
(8,388,608 / 16,777,216 / 33,554,432 bytes), for all three rankings. It writes
`frozen.json` before recording any holdout moves, then measures no book and
each distinct byte stream in a fresh process. No extra entries or padding to
make a sparse book look full. To repack or replay just one file:

```sh
d=out/books-7x5; p=out/book-7x5/book_probe
python3 scripts/pack_book.py "$d/candidates.db" "$d/demo.c4ob" --bytes 8388608 \
  --policy weighted --codec heights --reach "$d/reach.json"
python3 scripts/book_workload.py replay "$d/holdout.json" --probe "$p" --reps 3 --seconds 7200
python3 scripts/book_workload.py replay "$d/holdout.json" --probe "$p" --reps 3 --seconds 7200 --book "$d/demo.c4ob"
```

The BFS queue starts empty-board first, expands columns left to right, and
stores **actual identity** (absolute first-player stones plus a sentinel above
each stack). It never merges frontier states by reflection or dead colors.
Turn and ply are determined by the heights. A terminal queue row has no
children or book record. `Position::hash` is used *only* for the resulting
candidate pool. A completed row has full big-endian key (a SQLite BLOB for
unsigned sorting), ply, strong score, canonical move, cold search nodes and
nanoseconds for score + move. The generator then independently calls the
solver on the chosen child and requires the negated exact value. Verification
is not counted in the savings estimate. Marking the queue row complete,
inserting children and saving a verified result share one transaction. The
deadline kills the native process if necessary: no interrupted result is
published. Resume requires the same solver executable and ply cap.

**Synthetic workload, not telemetry.** Fixed seeded games alternate the
engine's side. It plays one exact optimal column on every turn. The opponent
chooses uniformly at random 30% of the time; otherwise it plays an immediate
win if available, or samples legal moves with center preference, weight
`width - abs(2*column-width+1)`. Training reach is the count of *engine queries*
at each canonical key, not the number of raw histories. Zero-node positions
are excluded. Shallow-first orders by `(ply,key)`; expensive-first orders by
descending cold nodes; weighted orders by `training_count * cold_nodes /
marginal_bytes` and skips unvisited positions. Ties prefer lower ply then key.
A compressed group's first row pays its index cost. Each policy continues past
unaffordable rows. These are deterministic heuristics, not knapsack optima.

The holdout seed and policies are fixed in advance. Replay clears the TT
between games, **not between turns**. All alternatives see the same full
games, including after a tied optimal move (the recorded optimal continuation
is replayed). The timer encloses the native score-plus-move API, excluding IPC,
trace parsing, and TT reset. Total and nearest-rank p95 are over all engine
turns, not isolated cold solves. Per-ply `hits_queries` is `[hits, queries]`.
`miss_delta_ns` and `miss_delta_nodes` compare the **same missed positions**
with no book, including any lost TT warmup. Pure lookup costs are measured in
a separate post-replay loop (1,000 repeated probes/position; hot cache).
Initialization, file length, allocated read-only payload bytes (excluding
object/allocator overhead), RSS immediately before/after load, and peak process
RSS are separate metrics. RSS counters are KiB from Linux `/proc/self/status`.

## C4OB v1

All integers are little-endian, without alignment padding. The 24-byte header
is `4s 8*u8 3*u32`: `C4OB`, version=1, width, height, key policy=1 (current
dead-stone normalization and minimum reflection), score encoding=1 (signed
two's-complement int8), codec, key width in bytes (8/16), reserved=0, record
count, index count, FNV-1a-32 of everything after the header. Each exact value
is a score byte and unsigned canonical column. Structural validation precedes
use; checksum is not a membership test or authentication. Both tools limit a
v1 file to the largest supported budget (32 MiB), including its header. A
sparse file with a plausible count cannot force an arbitrarily large allocation.

* **Flat (0):** no index. Full-width numeric keys, strictly increasing, each
  followed by its value. Binary search compares all key bytes.
* **Heights (1):** one 8-byte `(ply,count)` pair per nonempty ply, increasing.
  The index is followed by those groups in the same order. Low bits contain
  every column height in `ceil(log2(height+1))` bits, leftmost column first.
  Next come exactly `ply` color bits, bottom-up and column-major, from the
  normalized key. Unused high bits in the last byte are zero. Inserting a
  sentinel at each height recovers the full key; rows within a group are sorted
  by numeric code, followed individually by their value. No hash truncation,
  probabilistic matching, or expanded resident key array.

### Why a verified canonical move can be returned directly

For a reachable **nonterminal** board, fix a four-cell winning segment with
at least one hole. What matters for all continuations is its holes and which
colors are already present. `find_dead_stones` intersects four directional
masks. In the direction of this segment, a stone next to a hole, or behind
one occupied neighbor of a hole, is protected by `uncovered` or `covered_by_1`.
The only color that could be present solely farther away is the last stone of
`hole, X, X, O`; `covered_by_pair` protects that O. Thus for the ordinary
covered-stone rule, every color present retains a representative. Moreover a
one-color-plus-holes segment has **all** its stones protected: the only stone
three away is behind a same-color pair. Recoloring consequently cannot create
or destroy eligibility for either player.

The `too_short` exception belongs to no four-cell segment in that direction.
A `pinned` endpoint belongs only to its inward four. The two fixed opposing
colors one and three cells inward already block it. If the four has a hole,
that hole must be two cells inward: both blockers border it and neither can
be pinned in that segment (the interior one is not an endpoint; a pin from
the opposite end would require the hole to be occupied). Thus the block
survives simultaneous normalization. Already-full segments do not acquire
stones later; the original board is tested for game over, **not** a synthetic
board reconstructed from normalized colors.

Equal keys therefore give equal heights/ply, side to move, legal drops, and,
up to reflection, the same eligibility of each segment for every future move
sequence. The first winning ply (or draw) agrees, not just the winner. Hence
the value of **each** legal column agrees under the strong timing score.
This also covers ties and self-reflecting normalized keys. Store the verified
move in canonical orientation, undo reflection on lookup, and check legality.
Any change to these normalization or scoring assumptions requires a format
policy/version change.

## Correctness checks

```sh
for wh in 4:4 6:10; do
  w=${wh%:*}; h=${wh#*:}; b=out/test-book-${w}x${h}
  cmake -S . -B "$b" -DCMAKE_BUILD_TYPE=Release -DBOARD_WIDTH="$w" -DBOARD_HEIGHT="$h" \
    -DNUM_THREADS=1 -DNUM_TABLE_ENTRIES=8388617
  cmake --build "$b" --target book_probe -j2
done
python3 scripts/test_opening_book.py --small out/test-book-4x4/book_probe --wide out/test-book-6x10/book_probe
```

The tests generate tiny books from independent minimax values, verify values
of returned moves (allowing ties), genuine dead-color aliases and mirrors,
terminal and absent keys, malformed files, resume, budget skips, deterministic
bytes, and two reachable 6x10 positions differing **only above bit 63**.

## Measured native pilot

These are real, intentionally **underfilled** files, not extrapolations to
millions of positions. The [7x5](7x5) and [7x6](7x6) directories contain the
packing snapshots, reach counts, full traces, frozen selections, native timings
and all distinct MiB-budget books. The same four files serve all three budgets
on each board; use `shallow-*` for expensive-first too. Import a snapshot into a **new** database to reproduce
the books with no solving, e.g.:

```sh
mkdir -p out/pilot
python3 -c "import sqlite3,pathlib; sqlite3.connect('out/pilot/candidates.db').executescript(pathlib.Path('research/opening-book/7x5/packing.sql').read_text())"
cp research/opening-book/7x5/reach.json out/pilot/
python3 scripts/pack_book.py out/pilot/candidates.db out/pilot/test.c4ob --bytes 8388608 --policy shallow --codec heights
cmp research/opening-book/7x5/shallow-heights.c4ob out/pilot/test.c4ob
```

To reproduce from scratch, use the full recipe above with `--ply 4`,
`--solves 64 --seconds 150` (7x5) or `--solves 5 --seconds 210` (7x6);
increase the deadline on slower machines to reach the same solve count.
12/6 training games respectively, seed 7103. For `compare_books`, 7x5 used
`--bytes 8388608 16777216 33554432 144 --games 4 --reps 2`; 7x6 used the
default budgets and `--games 2 --reps 1`. Holdout seed 8209 for both.
Linux x86-64, AMD EPYC 9V74, GCC release, one worker, 8,388,617 eight-byte TT
entries, default pruning flags. Generation used the same search flags; its
wall times include concurrent work and are not gameplay benchmarks.

| Candidates | Verified rows | Cold score + move nodes | Cold score + move time | Generation wall time |
|---|---:|---:|---:|---:|
| 7x5 | 64 (plies 0–3) | 228,423,312 | 98.69 s | 99.95 s |
| 7x6 | 5 (plies 0–1) | 436,346,206 | 147.51 s | 147.59 s |

**7x5:** All three MiB ceilings produced the same files within each policy
and codec. Shallow and expensive selected identical sets and **tie for best
at all three budgets**. Weighted used fewer bytes but missed useful positions
unseen in training. Over 50 engine turns (four games played twice):

| Policy / codec | Rows | File / index / resident payload (B) | Hits | Total (s) | p95 (ms) | Load (µs) | Lookup hit / miss (ns) |
|---|---:|---:|---:|---:|---:|---:|---:|
| None | 0 | 0 / 0 / 0 | 0 | 9.253 | 1132 | — | — / 18 |
| Shallow = expensive, flat | 64 | 664 / 0 / 640 | 14 | 1.295 | 229 | 33 | 45 / 47 |
| Shallow = expensive, heights | 64 | 376 / 32 / 352 | 14 | 1.289 | 228 | 36 | 49 / 24 |
| Weighted, flat | 6 | 84 / 0 / 60 | 12 | 1.759 | 228 | 32 | 34 / 32 |
| Weighted, heights | 6 | 78 / 24 / 54 | 12 | 1.763 | 228 | 31 | 41 / 24 |

Shallow/expensive hit 4/4 turns at each of plies 0, 1 and 2, 2/4 at ply 3,
none thereafter. Weighted missed both ply-3 hits. The 64-row heights book
saved 7.96 s overall, **despite spending 0.74 s and 4,301,734 additional
nodes on its misses** versus those same turns without a book. The p95 remains
hundreds of milliseconds even though a hit takes nanoseconds. TT initialization
was 30–31 ms, peak process RSS 69,524–69,532 KiB (no book 69,532 KiB); the
immediate RSS delta on loading these sub-page books was zero at OS resolution.

**A tighter diagnostic ceiling, not a substitute for the MiB comparison:**
at 144 bytes, flat/height shallow packed 12/19 rows and took 2.979/2.854 s;
expensive packed 12/17 and took 5.080/4.956 s. The six-row weighted books
still fit unchanged and won (1.759/1.763 s). The extra compressed rows did
**not** buy extra hits in these four games: shallow hit 8 turns in either
representation, expensive 4. At the requested budgets compression delivered
the same gameplay savings in 43% fewer file bytes for the 64-row pool, not
evidence of faster gameplay (12.0 vs 21.2 ms saved per file byte, flat vs
heights, across the entire replay). For this underfilled sample flat is sufficient;
heights is useful for smaller distribution size. A capacity-driven speed win
requires a larger pool and more holdout games.

**7x6 control:** The ceiling again did not bind. Across two games (19 engine
turns), every candidate policy hit 1/1 at ply 0, 1/1 at ply 1 and 0 at all
later queried plies. At **each** of 8, 16 and 32 MiB the shallow/expensive
flat book had the lowest observed total. There is no convincing policy winner
on this control: hits and searched nodes were identical for all four books.

| Policy / codec | Rows | File / index / resident payload (B) | Total (s) | p95 (ms) | Load (µs) | Lookup hit / miss (ns) |
|---|---:|---:|---:|---:|---:|---:|
| None | 0 | 0 / 0 / 0 | 38.518 | 22312 | — | — / 15 |
| Shallow = expensive, flat | 5 | 74 / 0 / 50 | 13.262 | 10521 | 30 | 34 / 33 |
| Shallow = expensive, heights | 5 | 65 / 16 / 41 | 13.354 | 10484 | 28 | 39 / 21 |
| Weighted, flat | 3 | 54 / 0 / 30 | 13.425 | 10615 | 29 | 30 / 32 |
| Weighted, heights | 3 | 55 / 16 / 31 | 13.361 | 10484 | 31 | 40 / 21 |

The five-row flat file saved 25.26 s overall; its matched misses searched
**46,618,741 more nodes and took 10.61 s longer** than no book. TT/solver
initialization was 31–32 ms; peak process RSS was 69,516–69,536 KiB and the
immediate load delta again rounded to zero. At three weighted entries the
heights index costs more than it saves. These are measurements of short
native traces, not forecasts of a full 32 MiB book or of browser performance.
The timed reader preceded the final up-front rejection of files over 32 MiB;
the positive lookup and gameplay paths are unchanged.
