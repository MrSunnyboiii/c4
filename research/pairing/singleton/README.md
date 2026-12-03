# One matching for all unmatched lines

**Result:** a fixed set of disjoint replies can certify positions the original
attacker superset rejects. On empty 7x5, this removed another **49,164 of
2,786,920 nodes** beyond both merged pairing options. It is not another
odd-height-sized speedup: final median time was **686.5 -> 683.2 ms** in six
alternating trials, with overlapping ranges. On held-out single-worker 8x5
the time saving was 1.7%; on two workers the same batch was **13.4% slower**.
Keep this an independently selectable, **default-off** experiment.

## What was reproduced

Merged reference **`ae8c91bad079a36f50ceceb6376f03597640c13c`**. Linux
x86-64, two visible AMD EPYC 9V74 vCPUs, GCC 13.3.0. All runs used strong
scores, 8,388,617 table entries (64 MiB), no book/table files, affinity,
huge pages, or LTO. For the historical comparison, compiled the *same*
`scripts/benchmark.cpp` against each revision's own headers/sources at `-O3
-DNDEBUG -pthread`. Fresh process per case, one worker. Six passes, reversing
the order every other pass. All returned draw, move 3, child score 0.

| Empty 7x5 arm | Revision | Cold nodes | Cold ms, median [min, max] |
|---|---|---:|---:|
| Before popcount | `4555e02` | 5,916,267 | 1369.0 [1352.7, 1404.5] |
| Popcount only | `3d4c020` | 5,916,267 | 1359.0 [1346.2, 1398.7] |
| Odd-height only, pre-popcount branch | `ddc5f82` | 4,031,331 | 964.5 [955.0, 973.7] |
| Popcount + odd height; cap **off** | `ae8c91b` | 4,031,331 | 960.2 [955.6, 975.3] |
| Popcount + odd height + cap **on** | `ae8c91b` | 2,786,920 | 685.7 [682.9, 697.1] |

This reproduces the reported macOS **work counts**, not its absolute timings
or a reliable timing win from popcount. The last row, not 4,031,331, is the
baseline for the new experiment. In `build.sh` it is `cap`: both
`ODD_HEIGHT_PAIRING` and `CAPPED_PAIRING` ON, `SINGLETON_PAIRING` OFF. The
selected `single-window` adds `SINGLETON_PAIRING=ON`, `SINGLETON_WINDOW_GATE=ON`,
`SINGLETON_MIN_HOLES=0`. Matched release flags were `-O3 -DNDEBUG -Wall -g`;
no profiling or assertion overhead. Turning the switches off in the new
tree also reproduced the original and capped node counts.

Isolating the new rule on the user's **uncapped** combined configuration:
4,031,331 -> **3,971,206 nodes**, 965.0 [959.0,983.4] -> 963.8 [957.8,986.5]
ms (six alternating trials). This shows fewer nodes, not a convincing speed
difference. For the **capped** empty-board comparison the ranges were
684.9-702.6 ms merged and 680.2-693.9 ms candidate.

## Diagnosis before choosing the extension

The merge already has six `PROFILE_PAIRING` buckets; reused them rather than
adding duplicate counters. Discovery roots were empty 7x5, 8x5 `31`, 9x5
`77003108130`, and even-height 7x6 `02601`. `Search::static_search` may try
many positions that never enter `negamax`. The following are **static
events**, after earlier tactics/forced moves. `parity` means ineligible for
the **original** certificate; the merged cap still tried some such nodes.
First rejection wins (vertical before unmatched). All windows were integer
null windows, so useful tightening **without** an immediate cutoff was zero.

| Discovery board | Negamax nodes | Parity | Vertical | Unmatched horizontal/diagonal | Valid, unchanged | Tighten only | Cut |
|---|---:|---:|---:|---:|---:|---:|---:|
| 7x5 | 2,786,920 | 3,807,934 | 685,553 | 2,129,179 | 613,475 | 0 | 144,227 |
| 8x5 | 32,064,255 | 34,414,471 | 9,951,799 | 36,849,790 | 103,941 | 0 | 2,004,392 |
| 9x5 | 7,453,905 | 10,509,864 | 2,646,414 | 7,599,958 | 809,807 | 0 | 735,280 |
| 7x6 | 10,651,573 | 15,479,979 | 495,881 | 9,765,530 | 2,261,412 | 0 | 393,529 |

Following each decision, charge all actually entered descendant negamax
nodes (including the call itself) to its bucket. Ancestors overlap; this is
**not** predicted savings. Parity accounted for 51.9/47.1/48.8/52.7% of
inclusive work in table order, and already has the cap extension. Among
eligible failures, **unmatched lines dominated**: 39.8/44.8/44.6/43.2% of
all inclusive work, versus 5.2/8.0/5.6/1.0% vertical. This is the target.

## Certificate and proof

Use the existing, uncapped certificate on a legal nonterminal position with
an even number of holes. Pair empty cells down from each column top. An
odd-length column leaves one **currently playable** singleton at the bottom;
their total count is even. `B*` (B is the responder) contains old B stones
and reserved vertical uppers, but **no** new singleton assumptions. The old
test rejects possible attacker vertical fours and checks each other possible
attacker line for a guaranteed same-direction B line strictly below it in
the same columns. Only retry if this leaves unmatched lines, not a vertical
rejection. No change to odd-hole caps, TT keys, or move ordering.

For each remaining four, commit two free singleton cells **in that four**
as mates. Credit this pair to all overlapping fours that contain *both*.
Use one free-cell mask across horizontal, descending, then ascending lines;
within each direction process lowest column-major end bit first and take
the first two available endpoints. Fail if a line can't be covered. Greedy
failure is inconclusive; we don't search alternative matchings. A horizontal
row of opposite parity to the top cannot contain a singleton: reject cheaply.
The bitboard anchors are exactly the ones used by the merged race test.

**Legality, including before the reply.** Complete the partial matching on
the even number of leftover singletons arbitrarily. At the start of each A
turn all unused pairs are unopened. Gravity only lets A open a vertical
pair from below; B can play its upper cell. For horizontal/diagonal or
leftover singleton pairs, *both* cells were playable at the root and stay
playable until taken. If A takes one, B takes the other. The invariant is
restored unless the game has already ended. On A's opening move in a pair,
its other endpoint is **still empty**. On any later A move it belongs to B.
Thus even on the half-turn *before* B replies, A cannot own both endpoints
of any committed pair. We do **not** preassign one particular endpoint to B.

Suppose A first completes a four. It cannot contain an old B stone or a
reserved upper. The vertical test rules out a vertical four. A line with a
strictly lower B line cannot finish first by gravity. Every other A line
contains both members of a single committed pair, just proved impossible.
Hence `V(A) <= 0`. If `B*` already contains a guaranteed winning line, the
old [strong deadline proof](../README.md#why-the-retained-bound-is-sound)
applies unchanged: its last stone must be played while the cells above it
are still empty. Use the existing negative upper bound, **not an exact
score**. Only prune when the bound crosses alpha. No optimal reply or move
is discarded on a failed certificate.

**Falsification:** exhaustive 4x4 coordinate minimax (161,029 unique legal
states including terminals) found 3,680 additional certificates, no
violation. `0200` goes from unknown to at most draw; `01001023` to at most
-1. Two superficially stronger shortcuts fail:

| Rejected rule | Smallest 4x4 witness, zero-based | Prediction vs minimax |
|---|---|---|
| One singleton suffices to block a four | `003002` | At most 0, actual +1. A may take that endpoint. |
| Choose two singleton mates independently for each four | `02212333` | At most 0, actual +3. One line needs `(0,1)-(1,1)` and another `(1,1)-(3,3)`; there is no such matching. |

Neither witness has an immediate A win at the root. Exhaustive 4x5 subtree
`001123`: 592 additional certificates in 31,168 states. Additional discovery
samples on 5x4 and 6x4 found 60 and 42 in 3,000 each. The independent solver
uses coordinate segments, full minimax over all legal children and raw
occupancy for memoization, no pruning or reflection folding.

## When to pay for the retry

Measured three policies on discovery **before** timing holdouts. All retry
only after a cheap rejection. `single` then always tries; `single-window`
also skips when `alpha < 0` and `B*` has no four (even a successful draw
bound wouldn't cut). `single-deep` additionally requires at least 16 holes.
These are conservative gates, not assumptions that shallow lines are harmless.

| Discovery board | Median cold ms: baseline / always / window / window + depth | Nodes saved: window / depth |
|---|---:|---:|
| 7x5 | 696 / 685 / 683 / 694 | 49,164 / 24,032 |
| 8x5 | 8,671 / 8,621 / 8,584 / 8,718 | 607,941 / 163,406 |
| 9x5 | 2,064 / 1,975 / 2,001 / 2,022 | 368,517 / 123,301 |
| 7x6 | 2,827 / 2,787 / 2,781 / 2,819 | 240,891 / 130,184 |

Always and window searched identical serial trees. On empty 7x5, always
made 1,027,804 retries, 64,343 new certificates, 10,876 immediate cuts;
window made 685,265 retries and the same 10,876 cuts. Selected **window
without depth gate**. A separate two-repetition holdout policy comparison
(always/window/deep median batch ms) gave 282/289/283, 6556/6546/6673,
155/154/152, 369/369/368 by board order. The extra depth gate was not a
reliable wall-time win; neither is the window check always faster.

## Held-out measurements

Before diagnosis fixed two openings, two midgames, two endings per shape.
7x5/8x5 histories are in this directory (seed 20261203, reset per shape;
uniform random nonwinning drops to plies `4,5,14,16,N-9,N-7`, reject if
either side has an immediate win at the target). Reference scores for these
come from the unchanged solver, not an independent oracle. For 9x5/7x6
use rows 9 and 10 of each repository `opening_L3`, `midgame_L2`, `endgame_L1`.
No validation root or its reflection is a discovery root. Mirrors tested
for correctness, not counted as independent timing samples. Games may
share descendants. Fresh process and cleared table per trial; time `solve`,
repeat same root warm, **then** extract and fully solve the returned move's
child. Memory is process peak RSS including verification. Three alternating
repetitions per release arm; 50 s budget for cold+warm+move. 9x5 `568880`
was **unfinished** in both modes on both thread counts in all repetitions.
No inferred score, nodes or timing for it; 9x5 totals are for five roots.

| Board / workers | Median batch nodes: merged -> candidate | Cold ms: merged median [range] -> candidate median [range] | Mnodes/s |
|---|---:|---:|---:|
| 7x5 / 1 | 1,183,409 -> 1,169,876 | 283.7 [283.1,293.0] -> 286.1 [285.2,287.3] | 4.17 -> 4.09 |
| 8x5 / 1 | 23,929,169 -> 23,253,869 | 6660 [6619,6702] -> 6547 [6543,6574] | 3.59 -> 3.55 |
| 9x5 / 1 | 631,156 -> 626,764 | 153.3 [153.2,153.5] -> 155.4 [154.6,155.5] | 4.12 -> 4.03 |
| 7x6 / 1 | 1,424,081 -> 1,383,317 | 377.3 [375.9,378.8] -> 364.0 [363.8,369.4] | 3.77 -> 3.80 |
| 7x5 / 2 | 1,799,803 -> 1,642,385 | 238.9 [218.6,269.0] -> 229.2 [205.3,238.6] | 7.53 -> 7.17 |
| 8x5 / 2 | 30,758,582 -> 34,003,719 | 4503 [4503,4552] -> 5105 [5065,5311] | 6.83 -> 6.66 |
| 9x5 / 2 | 650,014 -> 652,969 | 91.8 [91.5,92.9] -> 92.5 [91.8,101.8] | 7.08 -> 7.06 |
| 7x6 / 2 | 2,271,452 -> 2,042,738 | 335.1 [332.2,345.0] -> 295.9 [294.8,296.6] | 6.78 -> 6.90 |

Parallel scaling (baseline -> candidate, one vs two workers) was
1.19x -> 1.25x, 1.48x -> 1.28x, 1.67x -> 1.68x, 1.13x -> 1.23x. All
parallel batches did extra work relative to serial. Dominant regression:
8x5 `16726` saved 511,441 nodes with one worker, but with two, median work
grew from 19.82M to 23.24M, **2897 -> 3434 ms**. Earlier release passes
also showed this reversal. Node count alone does not predict wall time:
7x5 `1012` saved 5,622 serial calls but took 215.4 -> 218.2 ms; 9x5
`6060160375815` saved 4,166 but took 148.0 -> 150.1 ms. 7x6 `105523`
improved 190.5 -> 180.1 ms. Endgame savings were negligible. Short
one-worker 7x5/9x5 batch time deltas even changed sign between the pilot
and final release builds. No broad claim about typical games.

Warm median serial batch nodes were unchanged (6,4,2,5); latencies were
0.405 -> 0.400, 0.394 -> 0.418, 0.279 -> 0.277, 0.377 -> 0.359 ms.
This tests repeated-root lookup/wakeup, not a warm opening suite. Final
release RSS range 69,184-69,548 KiB. No per-node storage added to release.

**Separate profiling, completed cold holdouts, one worker.** Counts are
incremental to the unchanged certificate on the candidate tree; saved nodes
are differences between complete uninstrumented solves, not a sum of
inclusive estimates.

| Board | Retry evaluations | Additional valid certificates | Actual new cuts | Nodes saved | Timed retry intervals |
|---|---:|---:|---:|---:|---:|
| 7x5 | 236,930 | 10,785 | 3,175 | 13,533 | 6.08 ms |
| 8x5 | 7,685,326 | 204,547 | 204,547 | 675,300 | 196.94 ms |
| 9x5 | 380,208 | 1,751 | 1,387 | 4,392 | 9.79 ms |
| 7x6 | 287,703 | 11,373 | 4,474 | 40,764 | 7.40 ms |

Intervals include clock overhead, about 26 ns/attempt. In a separate
clock-outside-loop test on 4,096 random histories per shape, ~10M eligible
`upper_bound_from_pairs()` calls took 33.4-33.6 -> 40.3-41.2 ms on 7x5,
30.8-32.1 -> 37.1-39.2 ms on 8x5; scan-only 2.2-3.7 ms. The raw-bound
API has no real search window. This estimates hot evaluation cost, not
incremental wall time in search.

**Validation:** compiled bounds vs scalar certificate, exact values and
**both** legal move values vs independent minimax on all 161,029 4x4 states,
the disjoint 6,644-state 4x5 subtree `10231023`, and 600 fresh deduplicated
sampled boards each on 7x5/8x5/9x5/7x6/11x5 including reflections (seed
20261205). No mismatch. At 11x5 the history
`88A016778325491A63710392A981314856652A2A400` and its reflection both give
a **new** -1 bound, exact -6, with different valid optimal replies. For
the hard games the baseline is not an independent oracle: cross-solved all
24 distinct timed child positions, and checked the completed reflected
roots/child values. Exact scores and moves for every run are in the data.
Cancellation followed by re-solve gave draw on empty 7x5 with 1 and 2 workers.
ASan+UBSan/assertions passed 11x5, including the independent late-game
sample. TSan again reported the pre-existing non-atomic shared TT read/write
(`Table::get` at `table.cpp:64`); parallel measurements are observational,
not evidence of C++ race freedom.

No key/field layout change. For 7x5/8x5/9x5/7x6/11x5 the header-inclusive
widths are 42/48/54/49/66 bits; partial-key widths 49/47/47/48/47. For
each, both same-index and adjacent-slot separation pass the original
[CRT check](../README.md#held-out-validation) at 8,388,617 entries, including
11x5 (minimum adjacent-key spacing >2.86 times its full raw key space).

## Data and reproduction

[Historical trials](historical.csv) and [all 1,652 search records](runs.csv.gz)
(`gzip -dc` to read). `held-initial` includes the timeouts; `held-final`
is the confirmation after factoring the shared alignment mask. No timed-out
row was replaced. `discovery-policy`/`held-policy` compare scheduling of the
same rule; `*-prof` includes clocks and must not be used for speed claims.
The [historical reproduction script](history.sh) uses immutable Git objects.
From the repository root, with CMake >=3.21 and Python >=3.10:

```sh
R=research/pairing
sh "$R/singleton/history.sh"
for t in 1 2; do
  for wh in '7 5' '8 5' '9 5' '7 6'; do
    set -- $wh; w=$1 h=$2
    for m in cap single-window; do sh "$R/build.sh" "$w" "$h" "$t" "$m" 8388617; done
    case "$w,$h" in
      7,5|8,5) set -- --positions "$R/singleton/${w}x${h}.txt";;
      *) set -- --first-opening 9 --openings 2 --first-other 9 --others 2;;
    esac
    python3 "$R/bench.py" "$w" "$h" "$t" "$@" --entries 8388617 --budget 50 \
        --repeat 3 --modes cap single-window > "out/held-$w-$h-$t.csv"
  done
done
for m in on single-nocap; do sh "$R/build.sh" 7 5 1 "$m" 8388617; done
echo '- 0' > out/empty.txt
python3 "$R/bench.py" 7 5 1 --positions out/empty.txt --entries 8388617 --repeat 6 \
    --modes on single-nocap > out/empty-nocap.csv
for spec in '7 5 - 0' '8 5 31 4' '9 5 77003108130 0' '7 6 02601 3'; do
  set -- $spec; echo "$3 $4" > "out/discovery-$1-$2.txt"
  for m in single single-window single-deep cap-profile single-profile single-window-profile; do
    sh "$R/build.sh" "$1" "$2" 1 "$m" 8388617
  done
  python3 "$R/bench.py" "$1" "$2" 1 --positions "out/discovery-$1-$2.txt" --entries 8388617 \
      --modes cap single single-window single-deep --repeat 3 > "out/policy-$1-$2.csv"
  python3 "$R/bench.py" "$1" "$2" 1 --positions "out/discovery-$1-$2.txt" --entries 8388617 \
      --modes cap-profile single-profile single-window-profile --repeat 1 > "out/profile-$1-$2.csv"
done
python3 "$R/oracle.py" discover-singletons 4 4 --prefix ''
python3 "$R/oracle.py" discover-singletons 4 5 --prefix 001123
for wh in '4 4' '4 5' '7 5' '8 5' '9 5' '7 6' '11 5'; do
  set -- $wh; w=$1 h=$2
  for m in cap single-window; do sh "$R/build.sh" "$w" "$h" 1 "$m" 8388617; done
  case "$w,$h" in 4,4) set -- --prefix '';; 4,5) set -- --prefix 10231023;;
    *) set -- --sample 600 --min-ply "$((w*h-10))";; esac
  python3 "$R/oracle.py" validate "$w" "$h" "$@" --seed 20261205 --independent --capped --singletons \
    --baseline "out/pair-$w-$h-1-cap-8388617/pairing_probe" \
    --candidate "out/pair-$w-$h-1-single-window-8388617/pairing_probe"
  LC_ALL=C "out/pair-$w-$h-1-single-window-8388617/test" --light
done
for w in 7 8; do
  python3 "$R/oracle.py" emit "$w" 5 --seed 20261206 --sample 4096 > out/cost-games
  for i in 1 2 3; do for m in cap single-window; do
    "out/pair-$w-5-1-$m-8388617/pairing_probe" cost < out/cost-games
  done; done
done
```

For sanitizer flags see the [previous experiment](../cap.md#reproduce);
add `-DSINGLETON_PAIRING=ON` to the 11x5 ASan+UBSan and 9x5 two-worker
TSan builds. No native macOS, WASM/Emscripten or Hyak allocation was
available here. For an **unrun** Klone replication, use the [bounded one-node
Slurm job](../README.md#reproduce-from-repository-root) with `cap single-window`
instead of `off on`, 8,388,617 entries in **both** builds, and
`--entries 8388617 --modes cap single-window --first-opening 11 --openings 12
--first-other 11 --others 2 --budget 45 --repeat 3`; keep builds/searches
inside the allocation and omit the empty-board addendum. No distributed
or cross-platform speedup is implied.
