# Keep the eager key and the shared two-slot table

**No candidate earned a solver change.** On the discovery opening a 2 MiB
table tier appeared to save 3.2% of elapsed time. On held-out 7x6 games with
64 MiB it instead took 3.3% longer cold and 4.6% longer to score all legal
children. At 256 MiB it was effectively tied. On 7x5 WASM it helped the
all-children workload but hurt score-plus-move. The solver, bindings, default
builds, and persisted formats are unchanged. The patches here are for replay
in a separate worktree, not recommended settings.

## What actually happens to a key

Baseline: merged `master` at `ae8c91bad079a36f50ceceb6376f03597640c13c`.
Both [previous experiments](../pairing/README.md) and their
[capped follow-up](../pairing/cap.md) inform this baseline: **both pairing
switches ON**, strong scores, no books, table files, huge pages or jitter.
One worker throughout timing.

* `src/solver/position.cpp`, `Position::hash`: intersect four directional
  dead-stone masks. `dead_stones_in_direction` tests exposure to holes,
  intervening stones/pairs, pinned borders and lines too short to win. OR the
  result into the mover's occupancy and add the column-height markers (one
  bit per column, computed by occupancy plus `BOTTOM_ROW`). Select the smaller
  of these digits and their horizontal reflection; ties keep the original
  orientation. This is a key for the **normalized** position, not a random
  hash of the history. No new recoloring or inference from present threats.
* `search.cpp`, `static_search`: collapse forced moves **before** computing
  the key. With more than 15 holes, probe eligible nodes and save the key,
  orientation and entry on `Node`. `negamax` reuses all three. Otherwise it
  computes a key and prefetches at entry; bounds and the static child sweep
  can return before the actual probe. `sort_moves` makes and unmakes temporary
  moves, but doesn't hash them. `put` uses the saved key, not another call to
  `hash`. New passes of `Solver::solve` can revisit the same board. Move
  extraction computes another root key.
* `table.cpp`, `prefetch/get/store`: the **home index** is `key % m`; try it
  and its successor (no wrap). `Entry::is_equal` checks nonempty and the
  **low-bit tag**, not the index or the full key. `entry.{h,cpp}` pack the
  biased score, type, oriented move, compressed work and tag into eight
  bytes. Same-key updates take precedence; preserve a same-key EXACT.
  Otherwise replace the slot with smaller work (ties prefer first).
  `get_node_type` can join opposing bounds into an exact **value**. LOWER
  raises alpha, UPPER lowers beta; neither automatically solves the position.
  `get_best_move` still searches the cached move's child, then legal
  alternatives if needed. No candidate bypassed that check.

## Opportunity, before changing the algorithm

First ran the merged `pairing_probe bench` on 7x6 fixture row 1 in
`opening_L3`, `midgame_L2`, `endgame_L1`. Cold nodes **10,651,573 / 15,662 /
0**, scores **+3 / 0 / -1**; see [baseline output](baseline.csv).
Separate single-worker instrumented builds reproduced those counts. The
following are cold counts for the opening `02601`, not estimates unless
marked as samples. [Full per-depth counters and microbenchmarks](discovery.txt).

| Question | Measurement |
|---|---:|
| Key computations: enhanced child / late prefetch | 4,388,202 / 8,935,928 |
| Already-computed key reused at recursive entry | 1,715,645 |
| Late prefetch followed by probe / never probed | 5,424,219 / 3,511,709 |
| Table probes: lookup hit / miss (not hardware cache hits/misses) | 1,840,649 / 7,971,772 |
| Immediate EXACT / LOWER / UPPER cutoffs | 6,702 / 1,027,823 / 748,530 |
| Bound hits that tightened without cutting | 0 (integer null windows) |
| Store into empty / same-key attempt / unrelated eviction | 4,338,161 / 51,538 / 815,870 |

There are **zero double hash calls on the same live search node**: the two
paths above are mutually exclusive. That does not mean zero repeats across
visits. Before normalization/reflection, sample raw mover-plus-height keys
by a deterministic 64-bit mixer at 1/256. **51,743 calls, 40,391 distinct
raw positions**: 21.9% were repeats within this solve. This samples by
identity, not by call, and does not count merely equivalent boards as
unchanged. The midgame sample was 98 calls / 80 distinct.

To measure evictions, shadow the **full** resident key for physical slots
`slot % 128 == 43`, retain an evicted key until reinserted, count its first
subsequent miss and the actual child-node delta at reinsertion. Of **5,073**
sampled eviction episodes, **78** had a later miss, **73** were restored,
**zero** restorations cost at least 64 child nodes; 259 inclusive child nodes
in total. Not all re-requests cause storage. This fixed slot sample is not a
uniform sample of visits. Inclusive work can overlap; it is not a
counterfactual count of nodes an ideal table would have saved.

Separately replay every 1,024th hash input, in encounter order, 128 passes
over 13,012 positions. For 1,665,536 calls, three passes gave **14.15-14.22
ns/call** for `find_dead_stones`, **2.27-2.29 ns** to reflect a word with the
same board shape, and **2.05-2.52 ns** for the scan/ply checksum control
(inclusive, separate loops, no per-call clock). This hot repeating sample
doesn't measure a cold TT load. `perf_event_open` for hardware cache misses
returned `ENOENT`; no CPU/uncore PMU exposed. Cache-miss counts and DRAM
bandwidth are **not measured**. We did not convert hit rate into an assumed
bandwidth saving.

## Three independent attempts

| Discovery, 7x6 `02601` | Median cold seconds [range], baseline → experiment | Nodes, baseline → experiment | Mnodes/s |
|---|---|---|---|
| [Defer late key until probe](defer.csv); no speculative prefetch | 3.229 [3.226, 3.352] → 3.445 [3.436, 3.525] | 10,651,573 → identical | 3.30 → 3.09 |
| [Bypass lookup and admission at ≤10 holes](shallow.csv) | 3.248 [3.232, 3.332] → 3.308 [3.295, 3.377] | 10,651,573 → 12,203,707 | 3.28 → 3.69 |
| [Cache-sized region for multiple full columns](tier.csv) | 3.257 [3.219, 3.298] → 3.152 [3.143, 3.288] | 10,651,573 → 11,110,962 | 3.27 → 3.53 |

1. **Deferral:** saving 26.4% of all key computations wasn't enough to
   compensate for losing the prefetch lead time. Same tree, slower nodes.
2. **Bypass:** the depth histogram shows very small stored subtrees near
   the end (e.g. 538,841 stores for 1,596,514 inclusive child nodes at ten
   holes). Search without those entries was cheaper per node, but lost
   useful bounds. On the 7x5 native cross-check, cold batch times were
   34.21 → 34.71 ms for [deferral](native-7-5-defer.csv) and 32.82 →
   35.20 ms for [bypass](native-7-5-shallow.csv).
3. **Tier:** retain prefetch and two adjacent slots. Two or more set
   top-header bits mean at least two full columns, hence fewer branching
   choices. Use this cheap *proxy*, not a claim about exact work, to select
   a 262,139-home region; other keys use the remainder. No extra per-entry
   bits, arrays, synchronization, or position state. Measured on discovery:
   unrelated evictions rose **815,870 → 4,197,875**, immediate cutoffs fell
   **1,783,055 → 1,769,388**. Of 32,236 sampled tier evictions, 2,224 were
   requested again; 2,162 restored, **22** at ≥64 nodes, 13,635 inclusive
   child nodes. On held-out `2135202`, evictions rose **5,373 → 221,732**,
   with 2 → 48 sampled restorations, none substantial. See the [baseline
   counters](held-profile-off.txt) and [instrumented tier](tier-profile.txt).
   No candidates were combined.

## Held-out end-to-end measurements

The fixed lists in [`trials.py`](trials.py) keep openings, associated turns,
children and reflected samples together. 7x6: rows 2-3 of `opening_L3`,
row 3 of `opening_L2`, row 2 of `midgame_L2` and `endgame_L1`. Independent
gravity histories on 7x5 and 5x7 (not rotations), plus 11x5. The initial
11x5 position proved static; retained it and **separately** added the first
non-immediate 26-32-ply position from `Game.sample(73031,2048,26)` taking
≥100 baseline nodes under a 3 s budget. It scored +6 in 227 nodes in both
arms; [all-children control](wide-control.csv). Not used to select a policy.

Fresh process/zeroed table for each workload. `cold` = full score, then
identical root warm **separately**. `move` includes full score plus validated
best move. `children` starts cold and scores **every legal child** full-window,
left to right with one shared table. `turns` starts cold and plays up to four
actual optimal consecutive turns, solving score + move each time. Clock
brackets solver API calls, not allocation, printing, move replay or
verification. Three paired repetitions, OFF/ON, ON/OFF, OFF/ON per family;
30 s per workload. All measured trials completed. No extrapolation to empty
large boards. One worker, Linux x86-64, Xeon Platinum 8370C, two visible
logical CPUs, GCC 13.3 `-O3 -DNDEBUG -Wall -g`, no native LTO. Shared host;
short times include wakeup and scheduling noise.

Median **batch ms**, original → tier (sum positions within repetition before
taking median). Source CSVs include individual ns, nodes, scores, moves,
init, and native process RSS for **every** repetition.

| Platform / table | Cold score | Score + move | All legal children | Four turns incl. root | Identical-root warm |
|---|---:|---:|---:|---:|---:|
| [Native 7x6 / 64 MiB](trials-7-6-8388617.csv) | 665.54 → 687.43 | 663.25 → 671.56 | 899.42 → 940.63 | 665.47 → 668.86 | .280 → .246 |
| [Native 7x6 / 256 MiB](trials-7-6-33554467.csv) | 719.51 → 720.85 | 699.29 → 702.43 | 980.04 → 978.38 | 694.93 → 701.22 | .300 → .275 |
| [Native 7x5 / 64 MiB](trials-7-5-8388617.csv) | 33.75 → 33.78 | 35.65 → 33.89 | 132.21 → 141.47 | 33.75 → 40.08 | .109 → .124 |
| [Same 7x5 families reflected](reflections.csv) | 22.74 → 22.85 | 22.82 → 22.82 | 143.49 → 138.79 | 22.78 → 23.63 | .152 → .131 |
| [Native 5x7 / 64 MiB](trials-5-7-8388617.csv) | 50.37 → 51.26 | 49.87 → 50.97 | 83.28 → 88.36 | 65.07 → 62.16 | .023 → .062 |
| [Native 11x5 / 64 MiB](trials-11-5-8388617.csv) | .050 → .031 | .026 → .029 | .001 → .001 | .031 → .032 | .028 → .028 |
| [WASM 7x5 / 64 MiB](wasm-7-5.csv) | 42.68 → 41.13 | 40.61 → 43.56 | 145.89 → 142.85 | 44.19 → 45.24 | .330 → .500 |

* 7x6/64 cold ranges **662.59-668.05 → 675.81-739.88 ms**. Cold work
  2,300,868 → 2,329,170 nodes (3.46 → 3.39 Mnodes/s); all children
  3,110,485 → 3,153,957 (3.46 → 3.35 Mnodes/s). Position medians:
  `2135202` 292.65 → 298.69 ms, `462043632` 258.17 → 267.63,
  `1305504441` 106.66 → 116.20; midgame 4.18 → 4.10, ending 60 → 61 us.
  At 256 MiB cold ranges **675.18-721.09 → 676.58-728.22 ms**; `2135202`
  improved 317.83 → 305.95 ms but `462043632` regressed 280.38 → 295.71.
* Real incremental turns aren't always identical-root hits. Excluding the
  first turn, 5x7 searched 41,655 → 41,658 nodes in 12.86 → 11.29 ms;
  7x6/64 only four nodes in 1.08 → .69 ms. The latter is not evidence of
  general warm-tree acceleration. The 7x5 native tier's 57.74 ms
  score+move repetition had the same work as its 33.37 ms repetition.
  Hardware counters were unavailable; the cause of the outlier is unknown.
* WASM: actual Emscripten 3.1.6 `-O3 -flto -pthread` under Node 26.13.0,
  128 MiB initial linear memory, **not** browser UI or network latency.
  All-children ranged **144.09-156.90 → 141.25-143.19 ms**, 464,159 →
  463,780 nodes (3.18 → 3.25 Mnodes/s). But score+move ranged 39.82-48.99
  → 41.47-47.93 ms; cold score ranges also overlapped. This is not a
  reliable website-wide win. No macOS ARM64, physical browser or Hyak/64
  worker measurement.

**Memory and startup:** `m+1` eight-byte slots = **67,108,944** or
**268,435,744 bytes**. The split uses `(hot+1)+(m-hot-1+1)` slots including
both overflow slots. Identical entry padding, worker handles, stats and
writer in both arms; no extra hot-tier allocation. The diagnostic shadow
sets and corpus are absent from both release arms. [Table constructor and
subsequent clear](init.csv) medians, OFF/ON: 26.51/26.89 and 5.23/5.10 ms
at 64 MiB; 102.04/101.00 and 21.92/22.71 ms at 256 MiB. Solver startup
including worker creation is also in the trial CSVs. Native process peaks
69,220-69,548 and 265,704-266,028 KiB across tier trials. Separate Node
`children` process peaks for `24251` were 136,900/137,144 KiB (Linux
`getrusage(RUSAGE_CHILDREN)` from a fresh parent per child); not all of this
is TT memory. No change to downloadable bytes is implied.

## Identity, bounds and limits

Let `b` be tag width and `K=2^(W*(H+1))-1` a conservative raw-key maximum.
For odd home modulus `m`, two different same-tag keys differ by `j*2^b`.
If overlapping probes can confuse them, `j*2^b = 0,+1,-1 (mod m)`.
The least positive possibilities are `m,k,m-k`, where
`k = inverse(2^b mod m, m)`. Thus `K >> b < min(k,m-k)` suffices,
**not just the usual same-index CRT test**. For the experiment, compute `k`
by halving 1 modulo odd `m`, `b` times. Regions never share a physical slot.
If either modulus fails, fall back to the original table *only if it passes*.
This additional guard is in the archived patch; baseline's size assertion
alone does not check adjacent-slot aliases for arbitrary custom moduli.

| W×H | Raw bits | Score / move / tag bits (type/work = 2/5) | `K >> b` | Tier at 64 MiB |
|---|---:|---|---:|---|
| 4×4 | 20 | 4/3/50 | 0 | split |
| 7×5 / 5×7 | 42 / 40 | 5/3/49 | 0 | split |
| 7×6 | 49 | 6/3/48 | 1 | split |
| 11×5 | 66 | 6/4/47 | 524,287 | **fallback** |

For 7x6, `min(k,m-k)` is 102,759 at 262,139 and 3,313,344 at 8,126,477;
the large main region 33,292,327 gives 887,289. For 11x5 the small region
gives only 56,621; the original 8,388,617 gives 1,501,666. This is why a
fast tiny lookup cannot simply be substituted on a 128-bit board.

* Directly compared both 64-bit halves of each key **and** the orientation
  flag, not just tags or solved scores. All **161,029 reachable 4x4**
  positions (26,740 terminals), and 256 independently sampled positions on
  **each** of 7x5, 5x7, 7x6 and 11x5, seed 20261203, zero mismatches;
  202/256 wide keys had nonzero high halves. These samples include
  reflections; 256/250/256/256 respectively had a full column.
* Same corpus: independent coordinate minimax (no pruning, TT bounds or
  reflection folding) checked both arms' full scores and each returned
  move's **child value**, with no moves on terminal boards. Existing oracle
  also checked the compiled pairing bounds. All timed 7x6 fixture values
  matched. The reflected 7x5 families had exactly reversed child-score vectors
  despite different search work. [`check.py`](check.py) verifies the full legal-child vectors,
  solves every distinct selected turn child with the baseline, and compares
  feasible endings directly to minimax. Hard fixtures are not a second
  independent minimax implementation.
* [`identity.cpp`](identity.cpp) stresses collisions at the start, end and
  adjacent homes, equal-tag neighbors, all bound types, score extremes,
  mirrored moves, and preserving an existing EXACT on update. Allows
  evictions but compares returned payloads against full keys. `test --light`
  and identity checks passed for both arms on all five dimensions and both
  7x6 capacities; only 7x6 has repository fixtures among these shapes.
  `pairing_probe cancel` interrupted `02601` and resumed to +3.
* ASan+UBSan/assertions passed active 7x6 identity and `2135202` (score -2),
  and 11x5 fallback identity, unit tests
  and independent sample. TSan with two workers reported `Table::store/get`
  and `Progress::completed_node` races. Worker mutexes protect different
  objects; a plain aligned `Entry` is not atomic. `Worker::stop` also
  writes a plain flag read during search. The archived indexing function is
  pure; it doesn't introduce another shared field or fix these pre-existing
  races. No parallel performance or correctness conclusion from serial data.

**Permanent book:** canonical keys, orientation, CSV rows and loader
semantics didn't change. A different RAM index changes where a loaded row
lives, not its identity, compressed size or transfer cost. Only faster
search could help book generation here; no book format change is justified.

## Replay

From the PR checkout. Native builds use CMake ≥3.21 and Python ≥3.10.
Use separate worktrees so neither diagnostics nor rejected code enter normal
builds. All output paths below are local.

```sh
R="$PWD/research/storage"
mkdir -p out
git worktree add --detach out/profile ae8c91bad079a36f50ceceb6376f03597640c13c
git worktree add --detach out/experiment HEAD
git -C out/experiment apply "$R/search.patch" "$R/tier.patch"
(
  cd out/profile
  sh research/pairing/build.sh 7 6 1 cap 8388617
  B=out/pair-7-6-1-cap-8388617/pairing_probe
  printf '02601\n163441113020550\n1141465142351133000452254232560240330\n' | timeout 60 "$B" bench
  git apply "$R/discovery.patch"
  sh research/pairing/build.sh 7 6 1 cap 8388617
  for h in 02601 163441113020550 1141465142351133000452254232560240330 2135202; do
    echo "$h" | timeout 60 "$B" storage
  done
  # For tier-profile.txt, additionally apply tier.patch and configure this
  # build directory with -DCMAKE_CXX_FLAGS=-DC4_LOCAL_TABLE_TIER.
)
cd out/experiment
R=research/storage
for spec in '7 6 8388617' '7 6 33554467' '7 5 8388617' '5 7 8388617' \
            '11 5 8388617' '4 4 8388617'; do
  set -- $spec
  for arm in OFF ON; do
    sh "$R/build.sh" "$@" "$arm"
    D="out/storage-$1-$2-$3-$arm"
    "$D/storage_probe" identity && LC_ALL=C "$D/test" --light
  done
  if [ "$1" != 4 ]; then
    python3 "$R/trials.py" "$@" > "out/trials-$1-$2-$3.csv"
    python3 "$R/check.py" "out/trials-$1-$2-$3.csv"
  fi
done
for arm in defer shallow; do
  for h in 5 6; do sh "$R/build.sh" 7 "$h" 8388617 "$arm"; done
  python3 "$R/trials.py" 7 5 8388617 --alternative "$arm" > "out/$arm.csv"
done
for arm in defer shallow ON; do
  for a in OFF "$arm" "$arm" OFF OFF "$arm"; do
    echo 02601 | timeout 30 "out/storage-7-6-8388617-$a/storage_probe" cold
  done
done
python3 "$R/trials.py" 11 5 8388617 --wide-control >out/wide.csv
python3 "$R/trials.py" 7 5 8388617 --mirrored >out/reflections.csv
for m in 8388617 33554467; do for a in OFF ON ON OFF OFF ON; do
  "out/storage-7-6-$m-$a/storage_probe" init
done; done

for spec in '4 4 --prefix' '7 5 --sample 256 --min-ply 25' '5 7 --sample 256 --min-ply 25' \
            '7 6 --sample 256 --min-ply 32' '11 5 --sample 256 --min-ply 45'; do
  set -- $spec; w=$1 h=$2; shift 2
  if [ "$#" = 1 ]; then set -- --prefix ''; fi
  D="out/storage-$w-$h-8388617"
  python3 research/pairing/oracle.py emit "$w" "$h" "$@" --seed 20261203 >out/hist
  for a in OFF ON; do "$D-$a/storage_probe" keys <out/hist >"out/keys-$a"; done
  cmp out/keys-OFF out/keys-ON
  python3 research/pairing/oracle.py validate "$w" "$h" "$@" --seed 20261203 --capped \
    --independent --baseline "$D-OFF/pairing_probe" --candidate "$D-ON/pairing_probe"
done
printf '02601\n' | timeout 30 out/storage-7-6-8388617-ON/pairing_probe cancel
for arm in OFF ON; do sh "$R/wasm.sh" 7 5 "$arm"; done  # em++ on PATH
python3 "$R/trials.py" 7 5 8388617 --wasm >out/wasm.csv
python3 "$R/check.py" out/wasm.csv
```

For sanitizers in the patched tree, configure a separate `-DMODE=DEBUG
-DCMAKE_BUILD_TYPE=Debug -DNUM_THREADS=1 -DNUM_TABLE_ENTRIES=8388617
-DODD_HEIGHT_PAIRING=ON -DCAPPED_PAIRING=ON -DBOARD_WIDTH=11 -DBOARD_HEIGHT=5
'-DCMAKE_CXX_FLAGS=-DC4_LOCAL_TABLE_TIER -O1 -fsanitize=address,undefined
-fno-sanitize-recover=all -fno-omit-frame-pointer'`. Build `--target
storage_probe pairing_probe test`; run `LC_ALL=C` for the same commands above.
Repeat on 7x6 for the split. For TSan use 7x6, two workers and
`-fsanitize=thread` instead of address/undefined, then `echo 163441113020550 |
TSAN_OPTIONS=halt_on_error=0 timeout 30 <build>/pairing_probe bench`.
On macOS these native commands are unverified. For a one-worker Hyak replay,
run the same build/trial block **inside** a one-node `salloc --nodes=1
--ntasks=1 --cpus-per-task=1 --mem=4G --time=01:00:00` allocation using the
site account/partition, `srun --pty bash`, and `BUILD_JOBS=1`. Do not infer
64-worker scaling from this experiment.

**Next storage question:** Can gravity simplify the vertical part of the
~14 ns dead-stone normalization while producing bit-identical keys and
keeping the existing prefetch lead time?
