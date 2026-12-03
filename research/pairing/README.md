# Reply pairs on odd-height boards

Follow-up: [pairing up to a defender threat on odd hole counts](cap.md).
Second follow-up: [covering unmatched lines with singleton pairs](singleton/README.md).

**Result:** extend an existing upper bound, not the set of exact table entries.
On three held-out 9x5 openings and two shorter positions, this removed 23.1%
of single-worker `negamax` calls and 19.3% of elapsed solve time. It did not
help every position. Keep `-DODD_HEIGHT_PAIRING=ON` opt-in: the parallel result
is mixed, and the empty 9x5 was **unfinished** in both modes at 15 s. No claim
about asymptotic complexity, WASM performance, or typical games.

## What the baseline already proves

Reference: `4555e02d198898f0bf9572c37a37321467cd5db5`. Scores below are from
the side to move; a win ending at absolute ply `t` has magnitude
`1 + floor((width*height - t)/2)` in a strong solve. Zero is a draw.

| Path at the reference commit | Preconditions and conclusion |
|---|---|
| `src/solver/solver.cpp`, `Solver::solve` | Previous mover already won: loss at ply `p`; current player already aligned: score the win at `p-1`. Test wins before a full-board draw. A playable own completion is an exact win at `p+1`. Otherwise iterate integer null windows in the physically possible score range. A fail high raises the lower bound; a fail low lowers the upper bound. An arbitrary bounded solve need not return the exact value. |
| `position.cpp`, `find_threats*`, `wins_this_move`, `find_non_losing_moves` | Shifted triples and gapped triples give unblocked four-completions in four directions (vertical only needs the space above). A legal drop is the first hole of a nonfull column. With **no immediate own win**, never support an enemy completion by dropping immediately below it if a move surviving the reply exists. This mask alone does **not** enforce a block in another column. |
| `position.cpp`, `is_forced_loss_next_turn`, `find_forced_move`; `search.cpp`, `static_search` | No safe drop, two playable enemy completions, or a single playable completion whose block supports another: exact loss at `p+2`. Otherwise a single playable enemy completion forces its block; absent that, a unique safe drop is forced. All alternatives lose on the next reply; the surviving move does strictly better in strong play. Play the chain, check full board, negate by actual turn parity, not by number of recursive calls. This already resolves immediately playable threat stacks. |
| `search.cpp`, `static_search`, `negamax` | If giving every empty cell to the mover still yields no four, cap the score at zero (not an exact draw). `can_opponent_win` exists but there is no corresponding explicit lower-bound check here. Once immediate win and loss-in-two are excluded, clamp to loss no earlier than `p+4` / win no earlier than `p+3`. Static child results are tested first; remaining recursive choices cannot win before `p+5`. A static cutoff can be just a window bound. The node counter counts `negamax` calls, **not** every static evaluation. |
| `position.cpp`, `upper_bound_from_evens_strategy`; `search.cpp`, end of forced handling | Only even height and even ply, nonterminal, no forced move at this call site. Reserve the unplayed, not-currently-playable even-row cells for the responder. Give all unreserved cells to the attacker for the purpose of testing possible wins. Decline for a possible vertical four or a horizontal/diagonal four not preceded by a same-direction responder four strictly below in the same columns. Otherwise cap at draw, or at a loss **by** the gravity deadline below. This is not predicting an exact final move. The restriction on board height, not the absence of an evens heuristic, is the opportunity. |
| `position.cpp`, `dead_stones_in_direction`, `find_dead_stones`, `hash`, `mirror` | Only for key construction, not game play. Per direction, exclude stones exposed to an empty cell, those one occupied step farther, and those covered by a like-colored pair leading toward an opening; also mark pinned edge patterns (opposite colors flanking a cell two steps away) and cells on lines shorter than four. Intersect all four directional dead masks. Preserve column heights, assign marked stones to `b0` in the key, then take the smaller of this and its left-right reflection. No vertical reflection, arbitrary column permutation, or assertion that all irrelevant stones were detected. `are_dead_stones_valid` checks possible winning *empty cells* before/after recoloring; it is not a general equivalence proof. Reflection maps the stored move back too; the search does not explicitly remove one child of every symmetric pair. |
| `search.cpp`, `get_node_type`; `table.cpp`, `get`, `store`; `solver.cpp`, `get_best_move` | A matching EXACT terminates; LOWER raises alpha and suggests a move; UPPER lowers beta. Before `width*height-15` plies static search also probes child entries and can return a bound without recursion. Classify against the original window; equal opposing bounds give EXACT. Two adjacent slots, replace preferentially by identity or least compressed work; preserve an existing exact entry for the same key. A cached move is not necessarily optimal (even a static child can beat the best recursive child); validate it by a child search, then try legal alternatives if needed. |

**Ordering is separate.** `Search::sort_moves` scores the mover's threats after
a trial drop; it discounts cells directly above enemy threats and weights
one-/two-level accessibility, total threats, center and a LOWER-entry move.
Multiworker search adds jitter. These weights are not proofs that a move may
be omitted. Neither ordering nor the TT policy changed in this experiment.

## Conjectures and counterexamples

Ranked by usefulness after trying to falsify them. Histories use zero-based
column numbers and stop at first win. Smallest means fewest plies among all
reachable **4x4** boards, not a global minimum for every dimension.

| Rank | Position property and prediction | Potential / evaluation cost / proof | Smallest counterexample |
|---|---|---|---|
| 1 | Even number of holes; reserve upper members of **top-aligned** vertical pairs, and check all attacker races. Same upper bound on odd as on even heights. | High on long odd-height searches; a few bitboard operations, then deadline scan only if needed. Constructive proof below. | None in exhaustive 4x4 or odd-height discovery subtree. |
| 2 | Drop just the even-holes condition; same reserved mask and race test should still suffice. | Would roughly double eligible turns; same cost. Reply strategy has a tempo gap. | `00010`: predicts at most -1, actual +2. Neither side has an immediate win. |
| 3 | Even holes and a responder line among the guaranteed cells should suffice for a win without testing attacker races. | Cheaper and many more cutoffs if true. Eventual ownership need not precede game termination. | Empty board: predicts at most -2, actual draw. |
| 4 | Two vertically adjacent empty own completions, neither player winning immediately: predict at least +1 even if the lower cell is not playable. | Cheap shift/intersection; would cut long threat races. No control over when the column opens. | `000033323222`: actual -2. Restricting to an enemy stack whose bottom **is playable**, with no immediate own win, recovers the existing loss-in-two rule. |

Discovery used `oracle.py`: explicitly enumerate legal four-cell segments by
coordinates; flat row-major occupancy, alternate legal drops, memoize exact
minimax over **all** children with no windows, tactical rules, key compression
or symmetry folding. Deduplicate by the two boards, retaining a legal history.
Full 4x4: **161,029** positions including terminals. The four predictions
were nontrivial on respectively 38,834 / 47,328 / 8,557 / 144 positions.
Odd-height discovery: all **31,168** continuations including the root after
`001123` on 4x5; counts 7,781 / 6,534 / 1,867 / 20. The shortest failures
there were `001123211` (0 vs +1), `001123` (-1 vs 0), and `0011233001031133`
(predict win, actual -2). No failed conjecture was implemented.

## Why the retained bound is sound

Let A be to move, B the responder, with an even number of empty cells in a
legal nonterminal gravity position. Pair each column's empty cells **from the
top down**. A column with an odd number of holes has one unpaired cell at its
lowest hole. Their total number is even. Each is already playable; pair them
arbitrarily across columns. After A opens a vertical pair, B drops in its
upper cell. After A takes a singleton, B takes its singleton mate. By induction
no pair is left half-open at the start of A's next turn. Gravity forbids A
from opening a vertical pair from above. This works even with full columns
and does not require the global first player to be A.

Let `B*` be B's stones plus all reserved uppers (even one-based rows on even
heights, odd rows on odd heights, **excluding playable holes**). Treat its
complement on the board as available to A, even though B also takes some
singletons. Every A alignment must lie in this superset. Reject the certificate
if a vertical A line exists. For every other possible A line require a `B*`
line in the same four columns and direction, strictly lower in every column.
By gravity all four lower cells must have been filled with B stones *before*
the upper line completes. Thus A cannot win first under this reply policy.
The bitboard subtraction tests the lowest responder line anchor in each column
digit; no responder anchor means no possible attacker anchor is safe to ignore.

Without a guaranteed B line this proves only `V <= 0`. With one, B must win:
the board cannot fill without completing it. A new vertical B line cannot
consist of reserved cells and old stones: each reserved cell has an empty
nonreserved mate below it, and all old stones are below the pair.
For a horizontal forced line in one-based row `r`, there are at least `H-r`
unfilled cells above its last stone when it completes. Thus the win is **no
later than** `N-(H-r)`, `N=W*H`. Use the lowest such line. Otherwise take
`r` as the highest still-empty member of *any* certified diagonal: this is
conservative for whichever completes first. In either case `V <=
-(1+floor((H-r)/2))`; in weak play just `V <= -1`. This gives A no obligation
to cooperate, and B may win sooner by another strategy. No optimal response
is discarded: the null window is cut only when this upper bound is at most
alpha, never by recording it as an exact loss date. `MAX_SCORE` means the
certificate declined. No decomposition or independence of columns is assumed.

## Held-out validation

The scalar certificate compares actual coordinate segments, not the C++
subtraction or shift masks. Compare it to the compiled bound at every eligible
validation position, even when the search would have returned earlier. Compare
exact scores and the values of **both** returned moves against minimax, not
just against one another. Terminal positions have no returned move.

| Held-out set | Unique positions | Loss / draw / win | Nontrivial bounds |
|---|---:|---:|---:|
| 4x5, every continuation of `10231023` | 6,644 | 1,846 / 2,863 / 1,935 | 1,276 |
| 5x5, sample from ply 15 | 256 | 70 / 64 / 122 | 28 |
| 7x6, sample from ply 32 | 256 | 98 / 14 / 144 | 6 |
| 9x5, sample from ply 32 | 256 | 132 / 4 / 120 | 6 |
| 11x5, sample from ply 45 (128-bit board) | 256 | 146 / 0 / 110 | 4 |

No mismatches. The 4x5 discovery root has a first-player stone at the bottom
of an edge; the held-out root has second-player stones at both bottom edges,
so even their reflected continuations cannot overlap. Samples use seed
20261130, uniform target ply through the last cell, uniformly chosen drops
excluding wins until the final drop; retry stranded walks. Include reflections,
deduplicate by actual occupancy, **not** modulo reflection. This is not uniform
sampling over positions. In shape order the samples include 48/92/110/138
terminals and 242/256/256/256 boards with a full column. Discovery never used
the benchmark openings. For hard positions the references are the unchanged
native solver and repository score fixtures, **not** independent minimax.
All seven distinct moves returned across the 9x5 timed trials, including
parallel ties, also achieved the expected value in the unchanged one-worker
solver when their children were solved full-window.

**Key capacity:** no key or entry format changed. In shape order 4x4, 4x5,
5x5, 7x6, 9x5, 11x5 the raw widths including headers are 20/24/30/49/54/66;
packed score widths 4/4/5/6/6/6; move widths 3/3/3/3/4/4; type/work 2/5;
remaining hash bits `b` are 50/50/49/48/47/47. A header distinguishes heights;
below it the bits encode the normalized mover's stones. Table index modulus
`m` is odd. Checking only same-index CRT capacity is insufficient by itself for
**adjacent** slots. For these builds verified both `m*2^b > max_raw_key` and
`min(k,m-k)*2^b > max_raw_key`, `k = inverse(2^b mod m, m)`: these exclude
different raw keys sharing low bits with index difference 0 or +/-1. Use
4,194,319 entries except 8,388,617 for 11x5; the smaller modulus does *not*
pass that sufficient adjacent-slot test on 11x5. Not a claim about all moduli.

## Native measurements

Linux x86-64, 2 visible vCPUs, AMD EPYC 9V74, GCC 13.3.0, C++20
`-O3 -DNDEBUG -Wall -g`, no LTO, strong scores, 32 MiB TT, no book, file I/O,
affinity or huge pages in search. Fresh process and cleared table per case;
**warm** repeats the identical root immediately, before move verification.
Timer brackets `solve`, not table allocation/clear or best-move extraction.
Wall time and all-worker `negamax` entries are per-solve deltas. Three
interleaved repetitions reversing OFF/ON order on the middle repetition;
60 s budget per cold+warm+move check. All fixture trials finished.
Peak process RSS (including verification) 36,480-36,668 KiB. See
[all 200 raw solve records](measurements.csv), including warm results and
separately instrumented trials; blanks mean *not instrumented*, not zero.

| 9x5 history | Score; move (1 worker) | Cold nodes OFF -> ON | Median cold ms OFF -> ON | Profiled evaluations / cutoffs |
|---|---|---:|---:|---:|
| `77003108130` | 0; 1 | 15,302,872 -> 10,227,306 | 3,740 -> 2,647 | 15,517,775 / 876,885 |
| `440267712` | -1; 4 | 26,953,087 -> 22,094,716 | 6,623 -> 5,685 | 29,165,635 / 531,533 |
| `257511505` | +2; 3 | 10,719,675 -> 8,392,543 | 2,687 -> 2,178 | 13,160,655 / 772,233 |
| `77123257515515003` | -2; 2 | 18,938 -> 18,768 | 4.10 -> 4.19 | 22,861 / 50 |
| `5751150535167886240132331372246` | +3; 6 | 68 -> 68 | 0.116 -> 0.121 | 102 / 0 |

| 9x5 cold batch | Median sum of wall times [min, max], s | Median total nodes | Mnodes/s | Positions/s |
|---|---:|---:|---:|---:|
| 1 worker OFF | 13.076 [13.027, 13.077] | 52,994,640 | 4.05 | 0.382 |
| 1 worker ON | 10.555 [10.505, 10.579] | 40,733,401 | 3.86 | 0.474 |
| 2 workers OFF | 8.856 [8.670, 8.875] | 65,525,838 | 7.40 | 0.565 |
| 2 workers ON | 8.546 [8.366, 8.658] | 59,760,812 | 6.99 | 0.585 |

Less work, not faster nodes. One-worker profiling counted 57,867,028 calls,
2,180,701 window cutoffs (3.77%); inside-call intervals summed to 1.557 s
(26.9 ns/call **including clock overhead**). Profiled total 12.809 s vs
10.555 s uninstrumented; do not time the algorithm using instrumentation.
Separately, 10,000,107 batched calls on 1,651 eligible 9x5 boards took
29.54-29.66 ms, scanning/summing plies alone 18.91-18.94 ms. That's about
3.0 ns/call including traversal on this hot, repeating sample, **not** the
incremental cost in search. Short searches may not pay for the extra work.

Two workers raced different move orders on a shared table. Observed scaling
OFF 1.48x, ON 1.24x vs their one-worker modes; both did more total work.
`257511505` **regressed** from 1.763 to 2.136 s median with two workers
(12.69M to 14.41M median nodes). The overall 3.5% time saving is much less
convincing than the serial result. Warm repeats: first four roots had zero
recursive nodes; endgame had two with one worker, four with two. Median warm
latencies across cases OFF/ON: 68/67 us serial, 94/82 us parallel. This mostly
measures wakeup/lookup, not a general warm-tree benefit. 7x6 control had
identical serial node counts in both modes (18,716,901/batch); 4.499 vs
4.495 s median. Its 556 us warm outlier had zero nodes; an OS/scheduling
delay is plausible, not established.

**Correctness limits:** TSan reported concurrent `Table::get` (`table.cpp:64`)
and `Table::store` (`:227`) on the same entry. These unchanged accesses are
not atomic; the per-worker locks are different locks. The plain stop flag and
unlocked progress fast path also merit separate review. Parallel readings are
observations, **not** evidence of C++ race freedom. The new calculation reads
only the private position; optional counters merge after workers stop. One-
and two-worker cancellation/resume smoke checks returned the cancellation
sentinel then score 0 for `77003108130`. ASan+UBSan with assertions passed
the 128-bit suite and independent sample with `LC_ALL=C`; with the host's
default locale LeakSanitizer reported 29 bytes in `newlocale` from
`tst/test.cpp:35`. Native `test --light` passed on 4x5, 7x6, 9x5, 11x5;
only the two middle shapes have repository fixtures. The Emscripten bindings
still use `solve`, `get_best_move` and `cancel`; no WASM or macOS run.

## Reproduce from repository root

Requires CMake >=3.21, GCC and Python >=3.10. No third-party Python modules.
`build.sh` deliberately selects `MODE=DEBUG` **with** `CMAKE_BUILD_TYPE=Release`
to get the flags above in all arms, without the optimise preset's linker flags.
The initial reference used the same `pairing_probe` timing loop compiled
against the untouched solver before changing search. Its cold counts matched
every OFF run; initial three opening times were 3.829 / 6.619 / 2.699 s.

```sh
R=research/pairing
for t in 1 2; do
  for m in off on profile; do sh "$R/build.sh" 9 5 "$t" "$m"; done
  python3 "$R/bench.py" 9 5 "$t" > "out/9x5-$t.csv"
  python3 "$R/bench.py" 9 5 "$t" --repeat 1 --modes profile > "out/profile-$t.csv"
  printf '77003108130\n' | timeout 30 out/pair-9-5-$t-on-4194319/pairing_probe cancel
done
for spec in '4 5 4194319' '5 5 4194319' '7 6 4194319' '11 5 8388617'; do
  set -- $spec
  for m in off on; do sh "$R/build.sh" "$1" "$2" 1 "$m" "$3"; done
done
python3 "$R/bench.py" 7 6 1 > out/7x6.csv
python3 "$R/oracle.py" discover 4 4 --prefix ''
python3 "$R/oracle.py" discover 4 5 --prefix 001123
for spec in '4 5 4194319 --prefix 10231023' '5 5 4194319 --sample 256 --min-ply 15' \
  '7 6 4194319 --sample 256 --min-ply 32' '9 5 4194319 --sample 256 --min-ply 32' \
  '11 5 8388617 --sample 256 --min-ply 45'; do
  set -- $spec; w=$1 h=$2 e=$3; shift 3
  python3 "$R/oracle.py" validate "$w" "$h" "$@" --independent \
    --baseline "out/pair-$w-$h-1-off-$e/pairing_probe" --candidate "out/pair-$w-$h-1-on-$e/pairing_probe"
  "out/pair-$w-$h-1-on-$e/test" --light
done
python3 "$R/oracle.py" emit 9 5 --sample 4096 > out/cost-histories
for i in 1 2 3; do out/pair-9-5-1-on-4194319/pairing_probe cost < out/cost-histories; done
```

`emit` with the validation arguments exports the exact dataset, one history
per line; samples and reflections are deterministic. For sanitizers use
`cmake -S . -B out/pair-asan -DCMAKE_BUILD_TYPE=Debug -DMODE=DEBUG
-DBOARD_WIDTH=11 -DBOARD_HEIGHT=5 -DNUM_THREADS=1 -DNUM_TABLE_ENTRIES=8388617
-DODD_HEIGHT_PAIRING=ON '-DCMAKE_CXX_FLAGS=-O1 -fsanitize=address,undefined
-fno-sanitize-recover=all -fno-omit-frame-pointer'` (one command); build
`--target pairing_probe test`, run `LC_ALL=C out/pair-asan/test --light`,
and substitute that probe as the 11x5 validation candidate. For the TSan
diagnostic use a separate 9x5 build, 2 threads, 4194319 entries and
`-O1 -fsanitize=thread -fno-omit-frame-pointer`; pipe `77123257515515003`
into `pairing_probe bench` with `TSAN_OPTIONS=halt_on_error=1`.

**Klone follow-up (not run):** use fresh hard rows 4-15 of `opening_L3`, plus
the same controls. Submit from the checkout with your account/partition and
a GCC/CMake environment. One node, one task, one build/search at a time per
allocation; per-case timeout records `unfinished`, never an imputed score.

```sh
for t in 1 4; do
  sbatch --nodes=1 --ntasks=1 --cpus-per-task="$t" --mem=4G --time=02:00:00 \
    --account="$ACCOUNT" --partition="$PARTITION" <<'JOB'
#!/bin/bash
set -eu
cd "$SLURM_SUBMIT_DIR"
export BUILD_JOBS="$SLURM_CPUS_PER_TASK"
export SRUN_CPUS_PER_TASK="$SLURM_CPUS_PER_TASK"
for m in off on; do srun --cpu-bind=cores sh research/pairing/build.sh 9 5 "$BUILD_JOBS" "$m"; done
srun --cpu-bind=cores python3 research/pairing/bench.py 9 5 "$BUILD_JOBS" \
  --first-opening 4 --openings 12 --budget 45 --repeat 3 > "out/klone-$SLURM_JOB_ID.csv"
for m in off on; do
  printf '%s\n' - | srun --cpu-bind=cores timeout 300 \
    "out/pair-9-5-$BUILD_JOBS-$m-4194319/pairing_probe" bench || {
    code=$?; if [ "$code" = 124 ]; then echo "empty $m unfinished"; else exit "$code"; fi; }
done
JOB
done
```
