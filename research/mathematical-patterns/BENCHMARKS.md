# Benchmark ledger

Unmodified master at the SHA in RESEARCH_STATE. Pre-change profile (not
timing evidence), [raw probe output](baseline.txt), from repository root:

```sh
mkdir -p build/patterns
g++ -std=c++20 -O3 -DNDEBUG -Wall -pthread -DC4_BOARD_WIDTH=4 -DC4_BOARD_HEIGHT=8 -DC4_NUM_THREADS=1 -DC4_NUM_TABLE_ENTRIES=1048583ULL -DC4_ODD_HEIGHT_PAIRING -DC4_CAPPED_PAIRING -DC4_PROFILE_PAIRING research/pairing/probe.cpp src/solver/*.cpp src/solver/parallel/*.cpp src/solver/util/*.cpp -o build/patterns/baseline
echo - | build/patterns/baseline bench
```

Empty 4x8: 308,231 recursive nodes. Of 323,157 pair calls, 157,690
unmatched rejections vs 27,403 vertical. Odd holes and unmatched lines
account for 3,147,932 and 2,830,090 inclusive downstream nodes (overlapping
ancestors, not savings). 22,900 cap cuts in 136,007 calls. Target both.

## Native interleaved measurements

[Raw trials](timing.jsonl) | [8 s follow-up](extension.jsonl) |
[per-root medians, ranges, NPS and memory](summary.csv) | [child checks](moves.jsonl).
AMD EPYC 9V74 VM, two visible CPUs, GCC 13.3 C++20 `-O3 -DNDEBUG`,
one worker, no books or persisted TT. Same unity build, 1,048,583 entries
plus adjacent slot (8,388,672 bytes). `master` uses unchanged default
rules, `pair` enables odd height and caps, `all` adds C-F, `reply` adds
existing FOUR_REPLY (width 4) or LOCAL_REPLY to pair where tested,
`both` adds C-F to reply. `tips/follow/race/debt` each add only one rule
to pair. Lab variants share runtime selection; master has no lab hooks.
No change to production builds. The theorem shortcut is **not** timed here.

Fresh executable per root and arm. Three rotated/alternating repetitions
of `Solver::score_move` cold then identical warm. Includes move validation
and lazy policy setup; excludes constructor (reported separately). Nodes
are deltas of merged `negamax` calls including move retrieval. Wall times
below are medians in ms. Process budgets include startup and both passes.
Stop repeating timed-out arms, never substitute the budget for a solve.
Clock/counter builds run separately after timings. All measured scores
agree across arms. All 37 distinct returned moves gave the negated score
on a fresh full-range child query with unmodified master.

### Discovery: cold nodes / ms

| Root | master | pair | all |
|---|---:|---:|---:|
| 4x8 empty | 462227 / 79.96 | 308231 / 52.10 | 137833 / 30.41 |
| 4x10 empty | 5190103 / 885.35 | 2955653 / 530.86 | 1266598 / 299.37 |
| 5x5 empty | 137082 / 22.76 | 56862 / 10.24 | 34696 / 8.54 |
| 5x6 empty | 196758 / 34.76 | 125050 / 22.78 | 53175 / 13.89 |
| 5x8 empty, follow-up | 6798421 / 1244.24 | 3526892 / 691.17 | 1374899 / 386.81 |
| 6x6 empty, follow-up | 5766505 / 1087.29 | 3632427 / 731.70 | 1730470 / 508.24 |
| 7x5 empty | 6049861 / 1095.77 | 2806024 / 575.43 | 1870919 / 530.65 |
| 7x6 `640210` | 6188025 / 1174.16 | 3505796 / 745.29 | 2090675 / 628.83 |
| 9x5 `65112110052` | 248810 / 52.57 | 246473 / 56.99 | 128038 / 43.85 |

On 4x10 `reply` already takes 745,965 nodes / 144.24 ms. `both` takes
442,448 / 111.17: **40.7% fewer and 22.9% faster over reply**, or 11.73x
fewer nodes and 7.96x speedup over master. Not 11.73x from the new rules
alone. On 4x8 the same comparison is 72,040 / 13.50 to 51,423 / 12.43.
On 5x5 it goes from 23,055 / 5.45 to 18,886 / 5.82 and on 7x5 from
2,225,345 / 512.12 to 1,728,602 / 540.98: less work but slower.

49 timeouts in 822 process records. All arms exceeded the 0.65 s empty
screen on 7x6, 8x5, 8x6, 9x5, 5x12. Partial 5x8 and 6x6 comparisons
were rerun separately at 8 s; no timeouts in 52 follow-up records. Other
budgets: 3 s small empties and 9x5 opening, 4 s 7x6 opening, 2 s held-out.

### Held out: not a general speedup

One seeded non-immediate midgame and one ending per shape (24 roots;
not population estimates), fixed before timing. Totals sum per-root medians.

| Build | Cold nodes | Cold ms | Warm nodes | Warm ms |
|---|---:|---:|---:|---:|
| master | 92656 | 20.701 | 36 | 2.451 |
| pair | 71418 | 17.383 | 36 | 2.437 |
| tips | 61017 | 16.396 | 36 | 2.425 |
| follow | 61216 | 17.760 | 37 | 2.343 |
| race | 69881 | 18.051 | 36 | 2.481 |
| debt | 60334 | 16.018 | 36 | 2.343 |
| all | 45219 | 17.463 | 37 | 2.341 |

For 8x5 middle, pair -> all: 15,715 / 3.49 to 5,608 / 2.35; for 8x6,
9,808 / 2.30 to 7,008 / 2.21. On the 128-bit 5x12 middle, 1,074 / 0.55
to 1,114 / 0.81. Worst relative time: tiny 4x8 ending, 44 / 0.135 to
19 / 1.632; scheduling noise can dominate. Node regressions are real:
8x6 ending 16 -> 18; 9x5 middle 164 -> 184. Pruning can change ordering
and reuse. Warm differences are too small for a speed claim.

Follow-up after seeing costly D: remove D only (`no_follow`). On new
7x6 `62654152530` pair / no_follow / all take 0.290 / 0.306 / 0.349 ms.
On 9x5 `58773455625444`, 64.60 / 67.99 / 75.84 ms despite fewer nodes.
Without D, empty 5x8 and 6x6 regress relative to all to 443.80 and
563.84 ms. No universal switch recommended.

### Cost and interpretation

`profile` counts successful TT probes / probes (including root hints),
recursive loop cutoffs / completed interior loops, and attempts / successes /
ns per rule. Tip success means at least one omitted move. D-F successes
are actual fail-lows. Timers include clock overhead, exclude shared plan
setup and perturb execution. Comparable profile node totals match timed
runs. On 7x6 `640210`, TT hits 15.41%, cutoffs 57.26%; C 428934/1502023
(52.27 ms), D 48595/2690855 (112.96), E 22400/2048050 (62.46), F
32998/1617891 (60.78). On 9x5's original opening D cut only 74/192331.
Raw rows give other shapes. Cold aggregate savings are actual node
differences, not summed inclusive subtree estimates.

C-F use scalar masks and no auxiliary heap table; the existing reply
tables and TT remain separate. Process high-water RSS medians were
15,228-19,752 KiB for master, pair and all, not a precise marginal memory
measure (includes launcher high-water effects). Constructor medians for
all ranged 3.27-5.87 ms. GCC/Linux only. No Emscripten here and no
multi-worker timings: known races preclude a controlled parallel claim.

## Series 3: proof-based opening queries

[Raw processes](visible/timing.jsonl) | [Proof and commands](visible.md#constant-size-opening-rule).
Base `fa1002a`, solver sources identical to series 1. GCC 13.3, one
native worker, same table, flags, counters and cold/warm protocol as
above. Three rotated repetitions per arm, stop on timeout. `five` uses
the **same master binary** with the opt-in history check, not the
pairing build. No iterative search or policy file load on a hit. Cold
median `negamax` calls / ms, except shortcut hits shown in ns:

| Position | master | pair | five |
|---|---:|---:|---:|
| Empty 5x5 | 137082 / 22.66 | 56862 / 10.39 | 0 / 60 ns |
| Empty 5x7 | 3605581 / 638.19 | 1310833 / 248.65 | 0 / 50 ns |
| Empty 5x8 | 6798421 / 1240.41 | 3526892 / 699.96 | 0 / 60 ns |
| Empty 5x9 | timeout (18 s) | 33419407 / 6265.62 | 0 / 50 ns |
| Empty 5x10 | timeout (4 s) | timeout (4 s) | 0 / 40 ns |
| Empty 5x12 (128-bit) | timeout (4 s) | timeout (4 s) | 0 / 50 ns |
| 5x7 `1` | 1681064 / 298.41 | 597887 / 113.53 | 0 / 70 ns |
| 5x8 `1` (miss) | 5104486 / 953.57 | 3277457 / 652.21 | 5104486 / 953.71 ms |
| 5x9 `12` | 31987813 / 5477.00 | 10332708 / 1976.34 | 0 / 150 ns |

71 processes including five timeouts. Completed scores match (zero
except +2 for the player to move at the 5x8 miss). The miss adds
about 0.13 ms in these medians, below a useful timing distinction. Warm hits
were 20-30 ns median vs 0.11-0.19 ms for completed controls (zero warm
recursive calls in all arms). Times this small include clock noise:
the meaningful difference is **elimination of the search**, not a
nanosecond speedup factor. The timer excludes parsing, constructing
the solver (3.28-5.62 ms across arm medians), and offline proof work.
RSS medians were 15404 KiB throughout, including launcher effects;
the rule adds no heap or TT entries. No general midgame, multi-worker
or WASM speed claim.

### What shrinks the proof search itself?

[Raw ablation](visible/ablation.jsonl), `python3 openings.py --ablate
visible/ablation.jsonl`. Fresh **synthesis** roots one round inside
the policies, not a lookup benchmark or unseen boards. All four
configurations found a defense. `plain` retains A-token colors in the
memo key and disables sealed exits, `seal` adds just the early follow
proof, `pool` drops just the spent token colors, `both` is the witness
generator. Both switches preserve token availability. Equal 512 MiB
memo per process. Three interleaved runs, one worker, no witness output.
Misses including replacements / median process ms including table setup:

| Root | plain | seal | pool | both |
|---|---:|---:|---:|---:|
| L `2200` | 1666531 / 536.75 | 1396743 / 480.05 | 1522980 / 518.80 | 1281003 / 468.06 |
| L `1200` | 4038827 / 959.01 | 3375739 / 839.46 | 3627313 / 895.61 | 3041147 / 797.81 |
| M8 `002` | 916302 / 394.43 | 822070 / 376.57 | 847142 / 389.77 | 764881 / 375.61 |

Together: 6,621,660 to 5,087,031 misses (23.2% fewer), 11,315,216
to 8,433,315 probes, 1890.18 to 1641.49 ms summed medians (13.2%
less). These are effects on this restricted AND/OR synthesis, not a
license to omit top colors in ordinary Connect Four or a production TT.
