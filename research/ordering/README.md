# Should a forced reply move a column up the search order?

**No, not as the fixed bonus tested here.** On the frozen single-worker holdout it used **27.0% more recursive nodes** and took **24.2% longer** than merged ordering. The extra work affected both the one-best-move and exact-all-child workloads. Keep the production solver unchanged. The result rejects this candidate, not move ordering as an optimization area.

## What the baseline gets wrong

The merged solver is `ae8c91bad079a36f50ceceb6376f03597640c13c`. `Solver::solve` repeatedly searches integer null windows. `Search::negamax` applies non-losing-move filtering, static child evaluations (including forced continuations), and TT bounds **before** calling `sort_moves` (`src/solver/search.cpp:148-228`). Only surviving recursive children can be reordered here. In `search.cpp:35-76`, the baseline scores the **immediate drop**:

```
1.2 * useful threats one cell above playable
+ 0.5 * matching LOWER-entry move
+ 0.5 * useful threats two cells above playable
+ 0.3 * all useful threats
+ 0.1 * normalized center distance from the edge
```

`Position::find_useful_threats` already discounts threats directly above an opponent threat. Thus accessibility and TT hints are not new features. Parity is used in static reasoning, not as a separate sort weight. The stored move is reflected back to local coordinates; EXACT returns without sorting, and UPPER is not a move hint. Child TT entries may refer to a different ply/player after forced moves. We did not add probes or treat bounds as exact labels.

The current guess statistic (`search.cpp:277-284`) measures whether the best *searched* recursive result was first/last; it cannot tell a beta cutoff from an exhausted node, or a costly miss from a cheap one. In a separate one-worker build we sampled about 1/2,048 branching visits by visit index, independent of cutoff outcome. Records include root history/pass, ply, original/effective window, ordered columns and component scores, available hint/type, forced-chain length, workers' recursive node deltas per tried move and the actual cutoff rank. An untried suffix is unknown. A last-child cutoff is still a cutoff. No recursive exact-child labeling was used for profiling.

| Discovery board | Branch samples | Cutoffs | First / last cutoff | Exhausted without cutoff | Nodes spent before cutter |
|---|---:|---:|---:|---:|---:|
| 7x5 | 380 | 220 | 182 / 9 | 160 | 795 |
| 8x5 | 2,466 | 1,502 | 1,309 / 45 | 964 | 13,836 |
| 9x5 | 4,604 | 2,758 | 2,371 / 77 | 1,846 | 9,861 |
| 7x6 | 3,926 | 2,316 | 2,005 / 80 | 1,610 | 14,929 |
| 8x4 | 75 | 46 | 38 / 1 | 29 | 43 |

Across completed sampled turns: 49,625,690 `negamax` calls, 25,197,866 exits before ordering, 940,304 single survivors, and 23,487,520 branching visits. No dropped samples or cancelled sample mistaken for a cutoff. Of 6,842 sampled cutoffs, 5,905 (86.3%) cut first; ranks 2 through 7 occurred 626, 184, 90, 31, 4 and 2 times. Earlier children cost 39,464 nodes vs 131,560 for the cutters. The 4,609 exhausted nodes cost 184,849 child nodes; moving a putative winner first would not eliminate all their other children. These are **inclusive** costs; nested samples can overlap. They are not projected whole-tree savings.

Earlier moves with more one-above, two-above, or total threats than the actual cutter cost 7,596, 2,651 and 14,703 nodes respectively (categories overlap); equal-score ties cost 6,007. This locates mistakes without asserting that threat count is bad in general. Only 116 sampled visits had a surviving parent TT hint. A larger (+2) hint bonus would pass just **one** observed earlier node. The same bonus for a drop followed by at least one forced reply would pass **2,941** observed earlier nodes, but would also promote **2,482 unsearched alternatives** ahead of known cutters. Their values and costs are unknown. This is why a trace rerank is not a performance result.

## Experiment boundary

Selected **one** change: add `2.0f` when the already computed static child is deeper than the position immediately after the drop. Not a reward per forced ply. No change to survivors, tie comparator, jitter, alpha/beta, TT format/replacement or pruning. The archived [three-line patch](candidate.patch) applies only to a research build-directory copy. [Freeze record](freeze.txt); SHA-256 of patch `8484c0bf7a684225b23a5b07a9f496ecbdceacc704aee0223482c08e116f1b4c`. No follow-up weight tuning on the holdout.

All rows use **`ODD_HEIGHT_PAIRING=OFF; CAPPED_PAIRING=OFF; HORIZON_WINDOWS=disabled (absent at this SHA)`**. Ordinary even-height pairing remains on. Linux x86-64, EPYC 9V74, two visible vCPUs, GCC 13.3.0, CMake 4.5.1; strong solves, release `-O3 -DNDEBUG`, no LTO, fixed 8,388,617-entry table, books/file I/O disabled. No ordering instrumentation in either release arm. One worker pinned to CPU 0; two workers allowed CPUs 0-1. Timed solver calls exclude table creation, parsing, reference checks and printing. Initialization is recorded separately.

The [manifest](cases.json) has 20 discovery and 20 held-out families, two openings, one midgame and one ending per shape per split. Use scored fixtures for 7x6/9x5, deterministic legal walks on the other shapes, including inexpensive positions rather than selecting only successes. Four consecutive turns per trace or stop at terminal; take immediate wins when choosing a continuation, otherwise use frozen seeded replies, not either arm's preferred move. This is not a representative sample of all website traffic. Split by whole trace. Checked actual colored occupancies under reflection for every queried root/child and against evaluated histories' ancestors in the other split; no overlap. An initial fixture choice **before profiling** was rejected by the overlap check. Manifest SHA-256 `d870300ab72352a106f5157d1243c9c55593e42e674908085cd995a2d344c396`.

Workloads have independent initial tables. `root` solves full-range twice (identical warm diagnostic). `best` times the full score and one validated best move, retaining the table across turns. `children` independently solves **every legal child full-range**, including losing and terminal moves, in left-to-right order, returning the entire parent-perspective vector. No root solve primes this table and no extraction is charged to each child. Cold latency is turn one of each fresh game; trace latency includes that turn. A terminal root returns its score with no move/vector. The actual web UI currently asks for one best move; the all-scores workload is deliberately different.

## Frozen release results

Five interleaved pairs per user-facing workload, reversing arm order on alternating repetitions. For each family take median costs across repeats, sum within each board/workload/cache stratum, then weight those ratios equally. Include a cold or trace stratum for a family only when **both arms finished it in all repeats**. The first turn of a timed-out trace may still be a completed cold measurement. No timeout is a slow measured solve. Retention required at least 10% fewer nodes and 5% lower time; neither was close.

| One worker, candidate vs baseline | Cold nodes | Cold time | Game trace nodes | Game trace time |
|---|---:|---:|---:|---:|
| Score + one best move | +24.5% | +22.9% | +26.5% | +24.5% |
| Exact score of every legal child | +23.7% | +19.8% | +33.2% | +29.6% |

| Board | Average node change | Average time change | Qualification |
|---|---:|---:|---|
| 7x5 | +47.0% | +44.6% | Both workflows, all four families complete |
| 8x5 | +76.7% | +68.5% | `434236235` all-child trace: 373,284 to 1,019,848 nodes; 73.9 to 195.9 ms |
| 9x5 | -39.8% | -38.1% | **Censored openings**; `3855464` best trace nearly halved, but its candidate all-child trace timed out in all five pairs |
| 7x6 | +61.7% | +56.5% | `115652` all-child traces unfinished in both arms |
| 8x4 | -10.6% | -10.4% | Genuine gain on this narrow control; insufficient to offset regressions |

The five overall paired time ratios ranged **1.239-1.267**, all regressions. The family-resampled 95% interval was **1.075-1.492** (4,648/5,000 resamples had a completed family in every stratum; conditional on available coverage). In summed matched game traces, openings cost 36.26M to 53.82M nodes, 8.07 to 11.48 s; midgames 386,454 to 369,918 nodes, 74.8 to 72.3 ms; endings just **52 to 52** nodes. These totals explain the cost, not the equal-weight endpoint. Throughput on those traces was 4.50 to 4.69 Mnodes/s: the slowdown is extra work, not simply higher cost per node. Median peak RSS was 69,368 KiB in both arms, maxima 69,564/69,500 KiB. Median identical-root warm solve was 38.7/38.0 microseconds; nearly all needed zero recursive nodes. Identical-root warmth is not representative of a new turn.

Fixed process budgets were 3 s (7x5/8x4), 5 s (8x5/7x6) and 6 s (9x5), including initialization. Besides the tabled timeouts, 9x5 `26465361` did not finish either full game-trace workload in either arm in any repetition; the candidate also missed its root+warm diagnostic deadline. The apparent completed-case 9x5 advantage is **not** a claim about all hard 9x5 openings. On discovery too, completed paired `best` traces took 13.01M to 21.18M nodes and `children` 9.77M to 14.51M. Held-out results were not used to adjust the rule.

Raw per-turn [one-worker measurements](data/held-one.jsonl.gz) include scores/vectors, moves, separate solve/extraction nodes and nanoseconds, initialization time, peak RSS, settings and unfinished cases. `report.py` emits the per-family and per-stratum comparisons.

**Two workers did not rescue the change.** On the prespecified 7x5/7x6 subset the candidate used 46.7% more nodes and 44.2% more time than the parallel baseline; the five paired time ratios ranged 1.376-1.599. For the 15 complete workload/family traces common to both worker counts, baseline went from 13.48M nodes in 2.92 s to 20.68M in 2.55 s (1.15x speedup, 1.53x total work, 4.62 to 8.12 Mnodes/s). Candidate went from 20.80M in 4.39 s to 29.72M in 3.55 s (1.24x speedup, 1.43x work, 4.73 to 8.37 Mnodes/s). At two workers only the candidate missed the 7x6 difficult opening all-child trace deadline, on all five trials. Peak RSS stayed below 70,000 KiB. See [parallel raw measurements](data/held-two.jsonl.gz) and the race caveat below.

**Ordering overhead, separately from release timing.** An initial candidate profiling run hit the deadline mid-record on the 9x5 discovery opening. Its incomplete file is explicitly excluded, not treated as an exhausted search. We then ran both profilers on all 20 discovery families with a 60 s *diagnostic-only* deadline; all completed. Mean sampled sort time, net of a back-to-back clock-read control, was 75.7 to 84.5 ns per branching visit (20.2 to 21.6 ns per candidate column). These are different visited node populations, not an isolated instruction-cost estimate. At the original baseline sampling rate, extrapolated branching-sort time was about 16% of the matched uninstrumented `best` latency. The cutoff-first fraction in the complete diagnostic went **down**, 86.7% to 83.1%; full trace work rose from 68.57M to 99.85M nodes. A forced reply says the opponent has little choice, not that the mover reaches the requested bound. Giving all such moves priority displaced useful cuts and created more branching visits (32.51M to 46.34M). It was not just a more expensive sort.

[Discovery archive](data/discovery.tar.gz) contains both release runs, original profiling records and the separate matched calibration. Extract into `out/` to re-run `analyze_profile.py`. A `sample` row stores history, pass, ply, original/effective alpha and beta, TT hint/type, survivor/tried counts, cutoff/stopped flags, sort/control ns, then one `column:score:one_above:two_above:total:forced_plies:recursive_nodes` field per survivor in search order. On cutoff the last **tried** field is the cutter; zero work in the untried suffix is not a negative label. Window-, hint-, board- and phase-specific breakdowns are in the summary JSONs. All 2,462 completed measured turns (including diagnostics) agreed with the out-of-band reference.

## Exactness and limitations

Both one-worker arms matched independent scalar minimax on all **161,029 reachable 4x4 positions**, plus 256 late states each on 7x5, 8x5, 9x5, 7x6, 8x4 and 128-bit 11x5. Compared exact scores, **all** legal columns and each returned move's value, not just move identity. Includes reflections, full columns, immediate and terminal wins and draws. [Separate full-range references](reference.json) cover 136 workload roots and 774 legal child scores; hard positions use the unchanged solver and known fixtures, not a purported independent exhaustive opening oracle. Both release and profiled baseline agreed on scores, moves and node counts for all 66 common discovery `best` turns.

`test --light` (the same sources built as `unit`) passed on all seven shapes. For shapes without fixtures it only exercises unit tests; those are not a substitute for the oracle. The assertion/ASan/UBSan 11x5 build checked survivor-set permutation, passed units and a 256-position independent sample. One- and two-worker cancellation followed by a fresh solve returned draw on 7x5 `620600`. The odd table modulus, packed score/move sizes and adjacent-slot fingerprint separation were checked: for modulus `m`, `b` retained fingerprint bits and `k = inverse(2^b mod m)`, `min(m,k,m-k)*2^b > 2^(W*(H+1))-1` on all seven shapes, including 66-bit raw keys with 47 retained bits on 11x5. Nothing about key identity changed.

TSan **did report races**: first report on the baseline was the unguarded read in `Progress::completed_node` (`src/solver/util/progress.cpp:25`); on the candidate it was the existing shared `Table::get` read (`table.cpp:64`). Both paths exist unchanged in both arms. The stop flag is also not atomic. Parallel measurements describe this binary on this machine, not C++ data-race freedom. No synchronization changes were mixed into this experiment.

See [native, Mac, browser/WASM and single-node Hyak reproduction commands](reproduce.md). Mac, WASM and Hyak timings are **unverified**; native child-vector timings are not browser latency.
