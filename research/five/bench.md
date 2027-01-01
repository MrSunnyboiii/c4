# Part 4: does the width-five reply bound pay for itself?

**Keep it experimental.** The existing local-window rule substantially reduces
opening work. It also helped the most expensive in-play roots we found, but
there is no general in-play speedup once first use is included. This is one
rule, not a combination of the separate policy-discovery results in this
directory. The existing **opt-in** CMake `LOCAL_REPLY` now also accepts
width 5 at heights 6–8; the default and every flag-off path are unchanged.

### What was tested

Baseline `8615ccc331929fdfd5af3f50a97daed7df37d87c`.
`Solver::solve` (`src/solver/solver.cpp:69-111`) bisects the **strong** score
via unit windows. `Search::static_search` (`src/solver/search.cpp:291-412`)
already handles immediate/forced play, then the existing paired and capped
bounds. At the surviving nodes the baseline still has TT lookups and/or
recursive search ahead of it. The candidate tests `Position::local_reply_nonloss`
(`src/solver/position.cpp:391-435`) here, **only for alpha >= 0**. Its costs
are constructing the table on first eligible use, four directional bit tests,
extracting five column heights and testing up to two table rows per query.

Same rule and proof as [the wide prototype](../wide/README.md#what-is-certified):
there is **one** legal full-board defender policy. It replies above the
attack, except for the empty special-column cross on even remaining holes
or a full column which requires a priority fallback. `(four local hole
counts, outside holes)` specifies *all five heights* at this width. By
induction after every attack/reply, each directional mask contains every
line endpoint that could avoid a future defender stone. The zero/one-hole
base retains all endpoints. A nonvertical line may also be rejected when
all four supporting squares imply an earlier defender four, excluding
bottom supports on which the cross can break the ordinary reply. The two
windows cover every segment. This argument depends on heights/legality and
the four-in-a-row length, not a height-five ceiling. If no attacker four
survives, the value is **at most zero**, not necessarily a draw. Returning
0 here is a fail-low; it neither proves a move nor stores an exact draw.

For width five at the measured heights, endpoint index max is
`3*(H+1)+H-1`, i.e. 22,26,30,34. H=8 **requires** 64-bit local masks;
the other three keep the prototype's 32-bit words. Shift operands are
unsigned; discarded bits beyond the word are outside every valid endpoint.
Indices use five base-`H+1` digits (at most `9^5-1`). The two windows are
*not* TT keys. Game keys (`Position::hash`) still encode the header and
current stones, modulo existing dead-stone and mirror canonicalization.
For these 30/35/40/45-bit boards even the low tag alone has room for the
whole hash (49/49/49/48 bits). Score field 5/5/5/6 bits, move field 3,
type 2, work 5. Odd 262,147-slot TT plus its extra adjacent slot = 2,097,184
bytes. No 128-bit code path was modified.

### Matched native measurements

Linux x86-64 Xeon Platinum 8573C VM, GCC 13.3.0, single-TU Release
`-std=c++20 -O3 -DNDEBUG -pthread`, no LTO or machine-specific flags,
one worker, both `C4_ODD_HEIGHT_PAIRING` and `C4_CAPPED_PAIRING` on in
**both** builds, no book or table files. One CPU affinity (1), serial jobs,
shared host, no exclusive-frequency or scheduling guarantee. Table construction
is a thread-safe function-local static. The profiling map is only updated by
the single worker; the main thread clears/reads it at rest, after the pool's
mutex/condition-variable `wait_all`. No claims about multiworker TT safety.

Fresh process/cleared TT per case and repetition; alternate/rotate build order.
Cold times include lazy policy init but not solver creation or move extraction.
Warm immediately repeats the same *exact solve*, with previous entries intact.
`ready` is **cold TT** with only policy init moved before the timer.
Raw timings include wall time through best-move extraction/child-value
check, cold and warm nodes/ns and process max RSS. Use the live-memory
experiment below rather than subtracting `ru_maxrss` (may include launcher).
Rates are recursive nodes per solve second; static visits aren't all nodes.

For each H=5,6 the screen generates 24 legal random nonterminal roots at
each of plies 5,8,11, excluding immediately playable fours by either side.
Freeze the top two **baseline nodes** per ply; never select by candidate
speedup. Different seeds, no screening, at H=7,8: three roots each at plies
`2H,3H`. Also one blind late root with five holes per height. Seed and
complete screen, including discarded roots, in `bench_run.py`/`bench_screen.jsonl`.
These are workloads, not frequency estimates for actual human play.

Three runs. Below, sum per-case median times, **ms**, not pooled medians;
work is deterministic. Parentheses are summed per-case min–max (not
confidence intervals). For every suite's variation, nodes/s and warm times
run `bench_summary.py`. Time budget 2.5 s **per process**, including move
validation; no subsequent timing repeats after a timeout for that build/case.

| Board / suite | Recursive nodes base → on | Cold ms base → on | Cold TT, policy ready (ms) | Warm ms base → on |
|---|---:|---:|---:|---:|
| 5x5 empty | 56,973 → 23,065 | 11.33 → 6.35 | — | .037 → .035 |
| 5x6 empty | 125,331 → 63,101 | 26.11 → 16.95 | — | .034 → .036 |
| 5x7 empty | 1,354,404 → 624,066 | 489.55 → 258.23 | — | .011 → .012 |
| 5x8 empty | 3,980,017 → 2,466,045 | 1340.51 → 928.04 | — | .062 → .066 |
| 5x5 expensive in play | 37,142 → 21,695 | 8.21 (7.40–12.17) → 9.92 (9.73–10.63) | 5.68 | .129 → .138 |
| 5x6 expensive in play | 235,323 → 143,287 | 48.66 (47.76–58.50) → 45.69 (42.28–59.63) | 36.48 | .170 → .212 |
| 5x7 blind in play | 9,224 → 4,785 | 2.64 (2.06–4.63) → 35.55 (25.54–46.69) | 3.24 | .152 → .121 |
| 5x8 blind in play | 2,780 → 2,008 | 5.24 (.80–10.90) → 45.35 (38.35–67.11) | .73 | .093 → .155 |

5x5 hard throughput fell from 4.52 to 2.19 Mnodes/s, 5x6 from 4.84 to
3.14. Lower throughput can still win by avoiding work. The two hardest
five-ply 5x6 solves (`30414`, `40014`) fell from 23.71/20.53 to 15.80/18.14
ms respectively, whereas the other four each **regressed** including init.
Similarly at 5x5: `04430`, `04344` improved, four deeper cases regressed.
The 5x5 late solve did just four nodes: .022 ms baseline, .846 ms first
use, .021 ms ready. The other late solves each had zero recursive nodes.
Do not treat a shared-CPU millisecond outlier as an algorithmic effect:
e.g. the *same* 5x8 blind workload baseline spans .80–10.90 ms with
unchanged nodes. Ready-table holdout speed ratios here are not stable.

#### All five first drops, independent cold solves

Median ms, **base / candidate**, in zero-based column order. No TT reuse
between drops; workload includes both orientations even when values tie.

| H | 0 | 1 | 2 | 3 | 4 |
|---|---:|---:|---:|---:|---:|
| 5 | 8.88 / 8.64 | 14.72 / 4.01 | 1.56 / 1.65 | 7.10 / 4.75 | 9.35 / 6.01 |
| 6 | 65.45 / 39.45 | 34.31 / 11.37 | 21.90 / 12.81 | 24.08 / 12.58 | 72.52 / 48.15 |
| 7 | 325.84 / 186.99 | 261.69 / 142.83 | 67.74 / 75.82 | 201.42 / 96.51 | 306.68 / 261.98 |
| 8 | unfinished / 1159.27 | 1266.68 / 779.78 | 828.84 / 497.24 | 1323.77 / 707.43 | unfinished / 2139.19 |

Empty **exact** strong score 0 for each height. From the **opening player's**
perspective the five move values are `[0,0,0,0,0]` at heights 5,6,7 and
`[0,-2,0,-2,0]` at 8. Raw probe child scores have the opposite sign (side
to move). Ties needn't return the same column. Distinct times for mirrored
positions need not mean distinct scores: ordering and reply-policy fallback
are oriented. At H=8 the edge solves are not a matched timing comparison.

#### Certificates vs actual cutoffs

`bench_profile.jsonl` records `[alpha,beta,arrivals,certificate_true,cuts]`
per *actual search window at the post-pairing site*. In the diagnostic only,
evaluate even at negative alpha to count useless firings. No times from
this binary enter performance comparisons. `observe=true` returns no cuts
and follows the baseline tree; `false` follows the candidate tree. Verify
completed node counts against uninstrumented via `bench_summary.py`.

| Suite | Baseline arrivals | Rule true (any window) | Of those, alpha >= 0 | True on pruned tree | Actual cuts on pruned tree |
|---|---:|---:|---:|---:|---:|
| 5x5 hard | 85,547 | 24,873 | 11,920 | 10,131 | 3,345 |
| 5x6 hard | 554,904 | 135,133 | 66,558 | 51,488 | 16,494 |
| 5x7 holdout | 21,298 | 6,677 | 3,269 | 2,128 | 634 |
| 5x8 holdout | 6,310 | 1,703 | 524 | 1,029 | 99 |

For instance 5x5 hard performs 30,380 eligible tests on the pruned tree,
not 85,547. Even though 11,920 baseline windows *could* cut, many disappear
when earlier branches are cut. At negative alpha a zero upper bound cannot
close the window. Counts are visits (including transpositions/repeated
searches), not distinct certified game states. At 5x5, 3,043 of the 3,345
actual hard-suite cuts were at `[0,1]`, the rest above zero; at 5x6 it was
9,227 of 16,494. The 104 diagnostic processes had three timeouts, all in
5x8 first drops: observe `0,4` and prune `4`. No count is imputed there.

#### First use / resident memory

`init-local` constructs only the policy table; three fresh processes.
Linux `/proc/PID/status` sampled live after solver construction, TT clear,
and terminal probe, after explicit policy init for candidate. RSS medians
in KiB, not allocations inferred by subtracting peak RSS.

| H | Policy bytes | Init ms median (range) | VmRSS base / on | Anonymous base / on |
|---|---:|---:|---:|---:|
| 5 | 248,832 | .97 (.84–4.83) | 5984 / 6280 | 2296 / 2536 |
| 6 | 537,824 | 4.33 (1.53–5.61) | 6012 / 6556 | 2292 / 2820 |
| 7 | 1,048,576 | 2.42 (2.38–7.27) | 6032 / 7064 | 2296 / 3320 |
| 8 | 3,779,136 | 9.42 (8.54–13.78) | 6028 / 9724 | 2296 / 5980 |

### Correctness checks and limits

* 390/392 timing processes finished. On each, cold and warm scores agreed
  and the returned legal column achieved the root score by a full child
  solve. All comparable A/B scores matched. The heatmaps check *all five*
  optimal columns on the tied 5x5/6/7 roots; the nonuniform 5x8 heatmap
  distinguishes optimal from suboptimal moves. No equality of chosen
  moves was required.
* 152/152 deduplicated extra comparisons passed: reflected root values on
  both builds, and fresh baseline solve of the reflection of each reported
  child. The six expensive 5x5 scores were `-2,0,+1,+2,+1,-2`, and at
  5x6 `0,+1,+2,-2,+2,0` (screen order). These are differential comparisons,
  **not** an independent game oracle.
* Separate **10 s** confirmations finished on both builds for *each* 5x8
  first drop, including both timed-out baseline edges, with child values
  checked by reflected baseline solves. These don't replace missing times.
  Terminal `0101010` scored `-10,-12,-15,-17` at H=5..8, with no move.
  Cancellation during an empty solve and successful exact resume passed on
  both builds at each height. See `bench_checks.jsonl`.
* The existing `test --light` (5x6 candidate) passed bit, position and table
  tests; the repo has no known-state fixture directory for 5x6. A separate
  UBSan 5x8 candidate verified `0101010` (terminal) and `23321040` (0,
  move 2), with no diagnostic. Neither test run is performance evidence.
* After moving the shape and `Mask` selection from the scratch builder to
  the opt-in source path, rebuilt Release probes at **all four heights**
  compared byte-for-byte identical (`cmp` against saved timed binaries).
  No retiming. Only the diagnostic build still injects counting hooks.
  `bench_mask.cpp` exercises both windows with exactly two holes in their
  last column; at H=8, bit 34 must be blocked and bit 33 must survive.
  All four mask checks and the rebuilt 5x8 probe passed UBSan.
* CMake 3.31.6 accepted `LOCAL_REPLY=ON` for 4x4, 7x5, 5x5–8;
  rejected 6x6 and 5x9 with it on; accepted 5x9 with it off and no
  `C4_LOCAL_REPLY` in the compile commands. Configuring is not a search.
  The normal (non-unity) 5x8 CMake build passed `test --light` (no
  known-state fixtures for this shape) and `pairing_probe verify 23321040`
  via stdin (0, move 2).

### Reproduce (repo root, GNU/Linux)

```
for h in 5 6 7 8; do
  for m in base on profile; do taskset -c 1 python research/five/bench_build.py "$h" "$m" || exit; done
done
for a in screen timing memory profile verify; do taskset -c 1 python research/five/bench_run.py "$a" || exit; done
taskset -c 1 python research/five/bench_checks.py
python research/five/bench_summary.py
taskset -c 1 python research/five/bench_build.py 6 test
taskset -c 1 out/five/bench/6-test --light
taskset -c 1 python research/five/bench_build.py 8 ubsan
printf '0101010\n23321040\n' | taskset -c 1 timeout 15 out/five/bench/8-ubsan verify
for h in 5 6 7 8; do
  g++ -std=c++20 -O1 -fsanitize=undefined -fno-sanitize-recover=all -DC4_LOCAL_REPLY \
    -DC4_BOARD_WIDTH=5 -DC4_BOARD_HEIGHT="$h" research/five/bench_mask.cpp -o "out/five/bench/mask-$h" || exit
  "out/five/bench/mask-$h" || exit
done
```

Normal 5x8 build used for the integration check:

```
cmake -S . -B out/five/bench/cmake -DMODE=DEBUG -DCMAKE_BUILD_TYPE=Release \
  -DBOARD_WIDTH=5 -DBOARD_HEIGHT=8 -DLOCAL_REPLY=ON -DNUM_THREADS=1 \
  -DNUM_TABLE_ENTRIES=262147 -DCAPPED_PAIRING=ON -DODD_HEIGHT_PAIRING=ON \
  -DCMAKE_EXPORT_COMPILE_COMMANDS=ON
cmake --build out/five/bench/cmake --target pairing_probe test -j1
out/five/bench/cmake/test --light
printf '23321040\n' | out/five/bench/cmake/pairing_probe verify
```

In the original build loop each base build was smoke-tested (`printf '01\n' |
timeout 4 out/five/bench/H-base cold`) **before** building its candidate.
Those scores were 0/0/0/0 and baseline nodes 33,489/95,804/749,528/2,177,924.
These are native measurements only; no Emscripten installed, nor macOS or
parallel measurements. Browser bindings (`ui/bindings.cpp:22`) call
`score_move` asynchronously; interactive initialization/latency on WASM is
**unverified**. No extrapolation to H≥9, to all legal positions, or to the
separate oracle/policy studies.
