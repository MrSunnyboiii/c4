# Where does a bound survive?

**Decision:** keep the table and move validation unchanged. Offer **one opt-in
change**, `-DHORIZON_WINDOWS=ON`, to the order in which the root asks questions.
At equal memory, parent-warmed native 7x6 analysis of all optimal columns took
**925 vs 1,031 ms** across 17 positions (median of three totals). Cold root
plus one best move took **733 vs 712 ms**. This does not justify a new default.

## Follow a solve at `ae8c91bad079a36f50ceceb6376f03597640c13c`

Scores are for the mover. Negating a child **upper** bound gives a parent
**lower** bound, not an exact value. Strong scores encode the absolute winning
ply; moving down the tree does not add a mate-distance adjustment.

1. `src/solver/solver.cpp`, `Solver::solve`: check previous/current wins before
   a full-board draw, then a playable own win. Otherwise intersect the caller's
   range with the fastest possible loss/win; return the physical bound if
   already outside. Start near the midpoint. For `[w-1,w]`, result `r >= w`
   proves `V >= r`; otherwise `V <= r`. Keep the result as the new endpoint.
   The next baseline probe hugs that endpoint. `parallel/pool.cpp` wakes the
   workers for **each** probe, takes the first result, waits for the workers
   to stop searching, and merges statistics. No prior root interval
   is explicitly carried between public calls.
2. `src/solver/search.cpp`, `Search::search/static_search`: cap at draw if the
   mover cannot make four. With no immediate own win, no safe drop or
   unblockable threats give a loss on the next reply. Otherwise a single block
   or unique surviving drop is forced. Clamp by earliest remaining win/loss,
   play forced moves on the node, check draw and invert the window each ply.
   At an eligible parity, reply pairs give an **upper** bound; a cutoff need
   not be an exact draw or loss date. Before `W*H-15` plies also probe the
   endpoint's entry: EXACT returns, LOWER raises alpha, UPPER lowers beta.
   `is_static` means *resolved for this window*. With no cutoff an UPPER can
   still return `beta` to its parent; `INF_SCORE` means no useful upper bound.
   A non-resolving forced frame returns the sentinel, not a naively negated
   one-sided bound. The mutated endpoint and its lookup survive, but the
   forced prefix and some non-cutting local bounds do not.
3. `Search::negamax`: orient the call by the **actual** turn parity after the
   chain. Prefetch if not already probed. Recompute physical/threat bounds;
   statically try non-losing children, raise alpha from their negated results,
   and tighten the remaining win horizon. Many exits here never write a TT
   entry. Otherwise reuse `Node::entry` or finish the late lookup **after**
   these child tests. EXACT exits; LOWER/UPPER tighten their respective side.
   A non-cutting LOWER supplies a mirrored-back heuristic move; recursively
   search sorted survivors until cutoff. `SEARCH_STOPPED` unwinds before the
   aborted result can be stored.
4. `get_node_type` compares to the **original** window. Reaching an equal,
   opposite cached bound promotes to EXACT. `Table::put/store` mirrors the
   move into canonical orientation, updates one of two adjacent slots, and
   favors replacing lower compressed work. A same-key exact resists rewrites
   (not collision eviction). Otherwise even a weaker same-side bound or an
   unequal opposite bound can replace the old information.
5. `Solver::get_best_move` tries the cached column, regardless of type, with
   the child window `[-V,1-V]`. Fail-low there proves the move attains the
   known exact parent score. On failure it scans legal moves, **including**
   the failed hint again. A PV repeats this at each ply. `ui/bindings.cpp`
   requests root score + one best move; `src/play.cpp::print_best_moves`
   instead probes **every legal child** to mark all ties, not their exact
   scores. Proving one move optimal does not classify its siblings.

**Concrete trace, zero-based `154645401`:** column 4 is forced at ply 9.
The baseline root windows were `[-1,0], [-5,-4], [-6,-5], [-7,-6],
[-8,-7], [-9,-8], [-13,-12]`; results `-4,-5,-6,-7,-8,-12,-12`.
At the ply-10 endpoint these were LOWER `4,5,6,7,8,12`, then EXACT `12`
when the opposing proof met it. The endpoint stored column 3, **not** the
root block. Extraction missed at ply 9; columns 0-3 lost immediately, then
`[12,13]` hit the exact child without entering negamax. Full-window child
values in parent orientation: `-16,-16,-16,-16,-12,-16,-16`. The candidate
proved the same -12 in five probes, 1,581 vs 49,359 nodes. In contrast,
`132224313146` has forced prefix `52`: the two-ply endpoint keeps the root sign.

## Which reuse is worth buying?

| Candidate | Observed opportunity and cost |
|---|---|
| Store both bounds | A max of known lowers and min of known uppers can cut on either side. **Equal-budget replay below:** gains exist, but fewer slots lose more cutoffs on the hard trace. Doubling a slot halves locality/capacity; a coherent wider update/merge needs synchronization, not two plain stores. Packing another score into 8 B instead costs key bits. |
| Order by an exact move | An exact hit **already terminates** at that node; an early exact child is already considered before recursive sorting. Extraction already tries the hint. A score-exact entry is **not a move certificate**: fail-low promotion may replace the lower-bound witness, and `best_move_col` tracks recursive children, not the static contribution to `value`. On warm `endgame_L1.txt:469` (`54100341611565104453364600042662`), the baseline's EXACT +1 suggested column 1 (value 0); validation returned column 2 (+1). Using an existing hint needs no new bytes/locks; certifying a move would need provenance or changed write/merge semantics, including loaded entries. Another child probe purely for ordering costs a hash and up to two reads. |
| Choose a different root window | On `21053514` the baseline walked from `[-1,0]` through `[11,12]`: 13 worker rounds, 107,290 nodes; best-move verification took zero nodes. A plain midpoint cut this to 20,494, but almost doubled nodes on `163441113020550`. An expanding stride took 50,092 on the former and increased work on `02601`. The selected policy tested short horizons **before** draw-adjacent windows: 4,047 and 10,291 nodes on the first two positions respectively. No extra entry, key calculation, probe or shared state. Each round still incurs the usual pool synchronization. Seeding from a *fresh* root TT lookup instead would charge all misses and often probe the wrong end of a forced chain. |
| Skip symmetric children | `Position::hash` normalizes dead stones and minimizes the key with its reflection; `is_mirrored == false` does **not** mean self-symmetric. If both actual colored boards reflect onto themselves, `c` and `W-1-c` have equal child values; keep the center once and map both columns back for all-ties output. Canonicalization already enables later TT hits, not free child generation. On `02601` only **487 / 24,197,603** parents reaching child generation were physically symmetric (931 eligible pairs before cutoffs); zero on the four other replay traces. No TT growth or synchronization needed for an on-the-fly test, but every tested parent pays a comparison. The empty root is a different workload. Not implemented. |
| Avoid repeated move/column work | Baseline cold extraction added **2 negamax nodes total** on the held-out set, but all-column marking added **2,305,424**. Most column work is not redundant: a fail-high may have skipped siblings entirely. A rejected hint can be skipped locally at no TT cost; forced blocks or a retained lower-bound witness could avoid some verification. A root-local classified-column mask costs O(width) bits and no inter-worker synchronization **if local**; returning one from workers would need to distinguish unsearched/one-sided results and transport it with the winning result. Adding masks to all TT entries would trade capacity for mostly unused data. Not measured as a speedup. |

### Equal-budget table replay, not an alternate solver timing

The real 8-byte table has `8,388,617+1` slots (67,108,944 B).
[`shadow.h`](shadow.h) observes the **same baseline lookup windows and attempted
writes**, without feeding anything back. A 16-byte full-key/lo/hi/work/move
layout gets `4,194,307+1` slots (67,108,928 B); same adjacent-slot and work
replacement policy, merge same-key bounds and preserve exacts. Count whether
each lookup *could cut* the supplied window. Counts are not nodes or time
saved: the trace would change if different lookups actually cut. The diagnostic
process holds **both** tables; its RSS and timing are not production measurements.

| Cold root + all columns | Lookups | Both cut | 8 B only | 16 B dual only |
|---|---:|---:|---:|---:|
| `02601` | 21,518,875 | 4,376,976 | 211,897 | 45,388 |
| `21053514` | 125,376 | 19,568 | 37 | 6 |
| `21640460120446` | 187,421 | 40,493 | 143 | 12 |
| `163441113020550` | 15,060 | 2,034 | 3 | 1 |
| `1141465142351133000452254232560240330` | 0 | 0 | 0 | 0 |

**Keys and concurrency.** `entry.h` uses a shifted score, 2 type bits,
`bit_width(W)` move bits and 5 work bits. For the tested 4x5, 7x6, 11x5
builds, raw key widths including headers are 24/49/66, score widths 4/6/6,
remaining tag widths `b` 50/48/47. For our odd modulus `m=8,388,617`, both
`m*2^b >= 2^raw` and `min(k,m-k)*2^b >= 2^raw`, `k=(2^b)^(-1) mod m`,
hold on all three. The second test matters because **adjacent** starting
indices can share a slot. Keeping the same fields and stealing a score's
worth of tag bits would already fail even same-index capacity on 11x5.
No key width, move representation, replacement policy or on-disk format
changes in the selected experiment.

The baseline shared `Entry[]` reads/writes are non-atomic. Per-worker stats
and pool wakeup locks do not protect them; even separate solver copies used
by `book.cpp` share storage. A same-key dual-bound merge needs a coherent
snapshot and must not combine records from different keys (e.g. a lock or
appropriate compare/exchange protocol). TSan on **unmodified baseline** with
two workers reported races in `Table::get/store`, `Search::stop`, and
`Progress::completed_node`; on the enabled build it also reported the
progress race. Alignment is not a fix. This PR adds no concurrent reads,
and does not claim parallel race freedom or scaling.

## Retained experiment

Bisect `[alpha,beta]` on integer scores. If both signs are possible, bisect
the longer side of zero instead (positive on ties): a large-magnitude strong
score corresponds to an earlier winning ply. This is a choice of **question**,
not pruning. In both cases `alpha < w <= beta`, so each unit-window proof
strictly narrows the interval or exits with a valid out-of-window result.
Neither side is assumed true; zero is still tested when necessary. Return
the search result, not a midpoint or a clamped endpoint. The root cancellation
sentinel still exits unchanged; weak-only builds retain the original policy.

Linux x86-64, EPYC 9V74, GCC 13.3, `-O3 -flto -DNDEBUG`, one worker, caller
and worker pinned to CPU 0. No book, table files, pairing extensions or huge
pages. Fixed 7x6 fixtures: rows 11-14 of opening L1/L2, midgame L2, endgame
L1; row 12 of opening L3. Three interleaved repetitions reversing executable
order on the second. Fresh process per sample. **Cold:** empty table.
**Parent:** first analyze the parent with the same interface, then play the
fixed last column; no identical-root priming. Timers exclude allocation and
parent setup, include worker dispatch; full time ends after the best move
or all-optimal mask, before printing. These are native solver costs, not
browser rendering/WASM measurements. RSS is process high-water including setup.

| Workload, base -> candidate | Root ms (median) | Full ms (median; ranges) | Root nodes | Full nodes | Root / full Mnodes/s |
|---|---:|---|---:|---:|---|
| Cold, best | 711.9 -> 732.8 | 712.2 [704.7-712.5] -> 733.0 [726.6-733.4] | 3,428,902 -> 3,454,634 | 3,428,904 -> 3,454,649 | 4.82/4.81 -> 4.71/4.71 |
| Parent, best | 601.6 -> 577.8 | 601.8 [596.1-605.4] -> 578.0 [574.5-582.9] | 2,796,455 -> 2,560,886 | 2,796,457 -> 2,560,901 | 4.65/4.65 -> 4.43/4.43 |
| Cold, columns | 723.8 -> 727.3 | 1,216.7 [1,205.1-1,234.7] -> 1,222.7 [1,216.9-1,248.2] | 3,428,902 -> 3,454,634 | 5,734,326 -> 5,769,103 | 4.74/4.71 -> 4.75/4.72 |
| Parent, columns | 546.1 -> 511.2 | 1,030.6 [1,025.7-1,139.4] -> 925.1 [924.1-931.8] | 2,537,990 -> 2,270,409 | 4,762,752 -> 4,151,815 | 4.65/4.62 -> 4.44/4.49 |

Node counts (negamax entries, **not** static evaluations) were identical
across repetitions of each case. Peak RSS 69,164-69,320 KiB baseline,
69,164-69,316 KiB enabled. All **408** measured analyses finished within
60 s/process. [Raw samples](measurements.csv) include mask, nodes, ns and RSS.
`bench.py` independently runs the baseline full-window for **every legal
child** before timing, checks the best child value against the fixture, and
checks each timed move or entire mask against those values, allowing ties.

The L3 opening dominates the totals: parent-warmed all-columns went from
961.5 to 853.0 ms there. Its slowest baseline repetition took 1,068.6 ms
with unchanged node count (wall-time variation, not more search; cause
not isolated). Cold best on the four high-magnitude L1 openings improved
6.57 to 1.26 ms, but the four L2 openings regressed 54.96 to 63.63 ms.
Near a draw, distant probes can add work; changed search order also leaves
different bounds for subsequent children. Endgames often do no recursion,
so extra pool rounds can dominate. The warm result is not a universal win.

## Reproduce (Bash, repository root)

```bash
b=out/bounds
mkdir -p "$b/reference"
git archive ae8c91bad079a36f50ceceb6376f03597640c13c src | tar -x -C "$b/reference"
flags=(-std=c++20 -O3 -flto -DNDEBUG -DC4_NUM_THREADS=1 -DC4_NUM_TABLE_ENTRIES=8388617ULL -pthread)
for mode in ref opt; do
  s="$b/reference/src/solver"; opts=()
  if [ "$mode" = opt ]; then s=src/solver; opts=(-DC4_HORIZON_WINDOWS); fi
  g++ "${flags[@]}" "${opts[@]}" -I"$s" "$s"/*.cpp "$s"/{parallel,util}/*.cpp \
      research/bounds/probe.cpp -o "$b/$mode"
done
taskset -c 0 python3 research/bounds/bench.py "$b/ref" "$b/opt" > "$b/results.csv"
"$b/ref" trace best 154645401
"$b/ref" values columns 54100341611565104453364600042662
```

For equal-budget replay, instrument only the reference build. The search
never consults the diagnostic counters:

```bash
s="$b/reference/src/solver"
sed -e '/node.entry = table.get(node.hash);/a\        shadow.read(node.hash, alpha, beta, node.entry);' \
    -e '/^    table.put(node.hash/i\    shadow.put(node.hash, type, value, num_child_nodes);' \
    -e '/int value = -INF_SCORE;/i\    shadow.children(node.pos, non_losing_moves);' \
    "$s/search.cpp" > "$b/shadow-search.cpp"
g++ "${flags[@]}" -I"$s" -include research/bounds/shadow.h "$s"/{entry,position,solver,table}.cpp \
    "$s"/{parallel,util}/*.cpp "$b/shadow-search.cpp" research/bounds/probe.cpp -o "$b/shadow"
for h in 02601 21053514 21640460120446 163441113020550 1141465142351133000452254232560240330; do
  timeout 60 "$b/shadow" cold columns "$h"
done
```

**Correctness checks:** native `test --light` (weak, strong and self-play on
1,000 known endgames) with default settings for the window policy and with it
enabled. Added bounded solves check the *direction and strength* of results
outside asymmetric windows. Enabled two-worker light tests and cancellation
followed by a fresh solve of `02601` (+3) also passed. Single-worker enabled
ASan/UBSan tests passed under `LC_ALL=C` (the first locale-dependent test
run reported a 29-byte `newlocale` allocation at process exit).

```bash
cmake -S . -B "$b/san" -G Ninja -DMODE=DEBUG -DHORIZON_WINDOWS=ON -DNUM_THREADS=1 \
    -DNUM_TABLE_ENTRIES=8388617 -DCMAKE_CXX_FLAGS='-O1 -fsanitize=address,undefined -fno-omit-frame-pointer'
cmake --build "$b/san" --target test pairing_probe -j2
LC_ALL=C UBSAN_OPTIONS=halt_on_error=1 "$b/san/test" --light
printf '02601\n' | LC_ALL=C UBSAN_OPTIONS=halt_on_error=1 "$b/san/pairing_probe" cancel
```

The independent unpruned minimax in `research/pairing/oracle.py` agreed on
scores, terminal handling and the value of every returned move: all 6,644
continuations on 4x5 after `10231023` (11 different tied choices), 256
sampled 7x6 endgames and 256 sampled 11x5 endgames (128-bit board), including
reflections. To repeat, build the existing `pairing_probe` for each shape,
with and without the window option, `NUM_THREADS=1`, `NUM_TABLE_ENTRIES=8388617`,
then run (set `ref` and `opt` to that shape's binaries):

```bash
python3 research/pairing/oracle.py validate 4 5 --prefix 10231023 --independent --baseline "$ref" --candidate "$opt"
python3 research/pairing/oracle.py validate 7 6 --sample 256 --min-ply 32 --independent --baseline "$ref" --candidate "$opt"
python3 research/pairing/oracle.py validate 11 5 --sample 256 --min-ply 45 --independent --baseline "$ref" --candidate "$opt"
```

For the TSan diagnostic use the same native benchmark sources with
`-O1 -g -fsanitize=thread -DC4_NUM_THREADS=2` instead of release flags and
one worker; run `benchmark 21053514 11`. Its timings are **not** used above.
ARM64 and WASM performance are unmeasured; the latter needs Emscripten
(`emcmake cmake -S . -B out/bounds/wasm -DMODE=WASM -DHORIZON_WINDOWS=ON
-DNUM_THREADS=1 -DNUM_TABLE_ENTRIES=8388617 -DWASM_INITIAL_MEMORY=134217728`,
then `cmake --build out/bounds/wasm`).
