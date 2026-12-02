# Pairing up to a winning square

**Result:** On previously unused fixture rows, a single extra certificate
reduced cold single-worker `negamax` calls by **37.3% on 7x6** and **27.0% on
9x5**, versus the merged reply-pair implementation **enabled**. Median batch
time fell 33.6% and 23.8%. Most of this is from the four expensive openings;
warm repeats and easy endings do not show comparable benefits. The additional
rule is off by default. It changes neither legal moves nor TT semantics.

## What was expensive?

Base `2b48985469f3a6359e7ab270355421f7fb020763` includes the merged native
population-count change. Rebuilt this commit, repeated its 7,668 independent
oracle comparisons and `test --light` on five shapes, then measured fixture
rows 4-5 before implementing any change. Repeat single-worker baseline counts
matched those original counts on every row. Do not compare new times to the
previous PR's times.

Profiled **discovery** games: the old experiment's first three `opening_L3`
rows and first `midgame_L2` / `endgame_L1` rows of each shape. At the end of
forced-move handling (`Search::static_search`), record the original
certificate's decision, not positions already solved by earlier checks.
Vertical rejection has priority if both races fail. A nontrivial certificate
is valid regardless of window; only `bound <= alpha` is a cutoff.

| Original decision | 7x6 visits | 7x6 downstream work | 9x5 visits | 9x5 downstream work |
|---|---:|---:|---:|---:|
| Ineligible: odd hole count | 26,230,726 | 52.5% | 62,210,066 | 49.8% |
| Possible attacker vertical | 1,136,136 | 1.5% | 12,987,345 | 10.2% |
| Unmatched horizontal or diagonal | 17,770,265 | 43.8% | 38,218,265 | 39.1% |
| Valid; no tightening | 2,715,959 | 2.1% | 4,480,717 | 0.9% |
| Valid; tightening only | 0 | 0% | 0 | 0% |
| Cutoff | 600,660 | 0% | 2,180,701 | 0% |

**Weighting:** for each node actually entered in `negamax`, assign the
worker-local counter delta across its whole call, including itself, to the
decision at the post-forced position. Unsearched siblings, static TT hits
and immediate cutoffs have no recursive work. Sum over roots, not an
unweighted average of games. These are **inclusive** subtree costs, so
ancestors overlap descendants; percentages indicate where expensive
continuations occur, not predicted savings. For example, on 9x5 `257511505`,
vertical rejection accounts for 39.7M inclusive nodes, vs 56.8M unmatched
and 91.2M parity. The cost mix varies by root. Tightening without cutoff is
instrumented, but impossible in the integer null windows actually used.

This favored addressing skipped parity rather than enumerating singleton
matchings on already eligible boards. The selected plan reuses enemy
completions already computed by search, tests at most **one** plan and
changes the parity of exactly one column. No speculative multi-plan search.
Unmatched lines on even-hole boards remain an opportunity; this experiment
does not loosen that race test or treat excluded cells as dead in TT keys.

## Rule and proof

Let A move next and B reply, with an **odd** number of holes on a legal
nonterminal gravity board. Choose an empty square `q` such that:

1. Adding a B stone at `q` would complete an existing four; B already owns the
   other three cells. `q` is **not playable**: the cell below is still empty.
2. The number `d` of cells strictly above `q` in its column is odd. All are
   empty. Temporarily exclude just those cells, not `q` or its support.
3. On the remaining board, pair each column's holes from its (possibly
   lowered) top down. Include B's existing stones and the upper cell of each
   vertical pair in `B*`. In its active-board complement, reject any potential
   vertical A four. For every potential horizontal or diagonal A four,
   require a same-direction `B*` four strictly below in the same four columns.

The implementation (`Position::upper_bound_from_cap`) chooses the first
eligible `q` in column-major, bottom-to-top order. Rejecting that plan does
not say the position is winning for A. Choosing a different cap after
reflection can change the quality of the bound, never the game value.

**Legality.** The active hole count is even. Each odd-length column leaves
one currently playable bottom singleton; there are evenly many, so fix any
matching between them. At the start of an A turn every remaining pair is
unopened. A can only open a vertical pair from below; B can legally drop
immediately above. Both singleton endpoints are playable until taken, so B
can answer with its mate. This restores the invariant. Crucially, `q` is the
top of a column with at least two active holes, so it is a reserved **upper**,
not a singleton. No one can play in the excluded suffix before `q` is filled;
whenever B fills `q`, the original three B stones are still there and play
ends. No assumption that A cooperates in entering the capped column.

**Who wins first?** Consider the first putative A win, on A's move *before*
the reply. It must lie entirely in the active complement of `B*`: no reserved
upper can have gone to A, and no move above `q` is reachable in live play.
Step 3 excludes a vertical line. For every remaining line, gravity required
all members of its strictly lower `B*` line to be filled on *earlier* turns.
Those cells can only belong to B, who would already have won. Contradiction.
This argument includes A playing directly below `q`; the support is **not**
removed from the attacker mask. B must win by exhaustion of the active cells
at the latest, since those include `q`.

**Strong bound, not an exact score.** With `N=W*H`, B wins by absolute ply
`N-d` (not in `N-d` more moves). Thus `V(A) <= -score_win_at(N-d)`, or at
most -1 for a weak solve. Earlier B wins are possible. The solver uses only
an upper bound to lower beta. Even-hole nodes still run the original
certificate, and a declined alternate plan doesn't skip search.

## Trying to break it

`oracle.py` enumerates legal columns and all coordinate four-segments; its
memoized minimax has no windows, tactics, pairing or reflection folding.
The scalar certificate builds column heights and compares segments, not the
C++ bit subtraction. DFS deduplicates by actual pair of occupancies. In all
**161,029** reachable 4x4 states, 2,216 new caps certified bounds; zero
violations. Among the 31,168 legal 4x5 continuations of `001123`, 175
certified. The shortest 4x4 violations of tempting variants (plies, not
shortest across all board sizes):

| Rejected change | History | Prediction vs exact value |
|---|---|---|
| Reserve a **playable** cap as though it had a lower mate | `00102` | At most -2; draw. A can take the alleged upper itself. |
| Ignore A lines through the support of the cap | `000121122` | At most -1; **+2**. Neither player currently wins immediately. The cap is column 3, zero-based row 2; its support can complete A's horizontal four before B replies. |
| Store the deadline as EXACT | `010213333` | -1 vs **-3**; a better defense wins faster. |

The compiled bound, exact solve and returned move values were independently
checked on the entire 4x4 tree and the disjoint 4x5 validation subtree
`10231023` (6,644 states, 36 new caps). Fresh held-out samples: 1,024 each
on 5x5, 7x6, 9x5 and 11x5 (128-bit); 22/2/6/4 new caps. Seed 20261202,
minimum plies 15/32/32/45, other generation details as in the
[original protocol](README.md#held-out-validation). Mirrored and full-column
positions included; no score, scalar-bound, or move-value mismatch. On
`2061413544555130505606064434601` (7x6), the cap gives -2 and independent
minimax gives -5. No packed field, key or table size change; the original
[capacity checks](README.md#held-out-validation) apply. This evidence is
finite; soundness relies on the argument above.

## Held-out performance

Rows **4 and 5 in each** of `opening_L3`, `midgame_L2`, `endgame_L1` for
7x6 and 9x5, fixed before profiling and not used to select the rule. Linux
x86-64, two visible EPYC 9V74 vCPUs, GCC 13.3, `-O3 -DNDEBUG -Wall -g`,
32 MiB (4,194,319-entry) TT, no book, affinity, table file, or LTO. Baseline
`on` = merged original pairing on both shapes; `cap` adds the single alternate
plan. No pairing counters/timers in either release arm. New process per case, clear
table, measure solve, immediately repeat warm, only then extract the move
and check its child's exact score. Three interleaved repetitions, middle
repetition reverses order. Budget 60 s per process; all finished.

| Board/threads | Median total cold nodes, original -> cap | Median cold seconds [range], original -> cap | Throughput, Mnodes/s |
|---|---:|---:|---:|
| 7x6 / 1 | 15,728,140 -> 9,862,232 | 3.993 [3.980, 4.022] -> 2.650 [2.644, 2.662] | 3.94 -> 3.72 |
| 9x5 / 1 | 125,471,438 -> 91,633,858 | 31.749 [31.354, 31.894] -> 24.198 [23.819, 24.275] | 3.95 -> 3.79 |
| 7x6 / 2 | 22,642,188 -> 14,069,648 | 3.258 [3.199, 3.319] -> 2.195 [2.157, 2.258] | 6.95 -> 6.41 |
| 9x5 / 2 | 189,769,377 -> 143,319,400 | 26.193 [25.208, 27.306] -> 19.313 [18.895, 20.440] | 7.24 -> 7.42 |

| Held-out opening | Score / move / child score | Cold one-worker nodes, original -> cap | Median seconds, original -> cap |
|---|---|---:|---:|
| 7x6 `640210` | +2 / 2 / -2 | 6,040,654 -> 3,476,519 | 1.486 -> 0.899 |
| 7x6 `140` | +4 / 3 / -4 | 9,677,183 -> 6,377,148 | 2.495 -> 1.749 |
| 9x5 `582783326` | 0 / 5 / 0 | 54,617,166 -> 37,058,704 | 14.370 -> 10.196 |
| 9x5 `84870856` | +2 / 4 / -2 | 70,848,744 -> 54,569,637 | 17.378 -> 14.000 |

All 12 fixture scores matched; independently of the candidate's move check,
all 12 distinct returned children were solved at full score range by the
one-worker merged baseline. That comparison on the hard games is **not**
an independent minimax oracle. [Raw solve records](cap-measurements.csv)
include all other exact scores, moves, nodes, time, process peak RSS and
profile deltas. Peak RSS range across release processes: 36,424-36,748 KiB.

**Limits and regressions.** Serial throughput per node dropped; saved work
paid for the rule. Three midgames saved nodes, one did not. Three endgames
had unchanged serial work; the fourth saved just one call. The zero-node
7x6 endgame regressed from 73 to 80 us median. Warm serial batches still
took only 2 (7x6) or 3 (9x5) nodes total: 359 -> 334 us and 367 -> 406 us
median, respectively. Do not infer a warm gain. With two workers the
`15762781688878672343301` midgame took **more** median work (9,082 -> 9,206);
the short `6553533671556700066117077118888048` ending took 58 -> 115 us.
Small timings include worker wakeup. Both parallel modes duplicated work:
wall speedups vs one worker 1.23x -> 1.21x on 7x6 and 1.21x -> 1.25x on
9x5. Scheduling and different move orders affect parallel work. TSan again
reported the pre-existing `Table::get`/`Table::store` race; these parallel
results are observations, not a race-freedom claim.

**Cost measured separately.** Additional `cap-profile` builds on the held-out
7x6/9x5 batches counted 11,236,136 / 113,879,226 calls with known opponent
threats, yielding **674,284 / 7,563,717 immediate cutoffs**. Cap intervals
summed to 0.310 / 3.140 s (~28 ns/call including clock and counter overhead).
Whole profiled batches were 3.770 / 34.071 s, *not* release timings.
`parity` in these profile rows still classifies the original plan; `cap_*`
is the separate subsequent attempt. In a clock-outside-the-loop microbenchmark
on 4,096 generated 9x5 histories, 10.0M old-plan evaluations on 1,687 eligible
boards took 30.14-31.14 ms. On 995 odd, nonterminal boards with threats, the
new evaluator took 28.16-28.69 ms with threats precomputed, like at the
call site; scan-only controls took 1.85-2.58 ms. That hot random cap subset
had **no successes**; its ~2.8 ns/call is not the marginal cost in search.

## Reproduce

Run from the root (Python 3.10+, CMake 3.21+, GCC). Builds are native release
without LTO using the existing `build.sh` settings. No Hyak, WASM or macOS
measurements, and no asymptotic or empty-board claim.

```sh
R=research/pairing
for t in 1 2; do
  for wh in '7 6' '9 5'; do
    set -- $wh
    for mode in on cap; do sh "$R/build.sh" "$1" "$2" "$t" "$mode"; done
    python3 "$R/bench.py" "$1" "$2" "$t" --first-opening 4 --openings 2 \
        --first-other 4 --others 2 --repeat 3 --budget 60 --modes on cap > "out/cap-$1-t$t.csv"
  done
done
for wh in '7 6' '9 5'; do
  set -- $wh
  for mode in profile cap-profile; do sh "$R/build.sh" "$1" "$2" 1 "$mode"; done
  python3 "$R/bench.py" "$1" "$2" 1 --repeat 1 --modes profile cap-profile > "out/cap-discovery-$1.csv"
  python3 "$R/bench.py" "$1" "$2" 1 --repeat 1 --modes cap-profile --first-opening 4 \
      --openings 2 --first-other 4 --others 2 > "out/cap-held-profile-$1.csv"
done
python3 "$R/oracle.py" emit 9 5 --sample 4096 --seed 20261202 > out/cap-cost-games
for i in 1 2 3; do for m in cost cost-cap; do
  out/pair-9-5-1-cap-4194319/pairing_probe "$m" <out/cap-cost-games
done; done
python3 "$R/oracle.py" discover-cap 4 4 --prefix ''
python3 "$R/oracle.py" discover-cap 4 5 --prefix 001123
for spec in '4 4 4194319 --prefix' '4 5 4194319 --prefix 10231023' \
    '5 5 4194319 --sample 1024 --min-ply 15' '7 6 4194319 --sample 1024 --min-ply 32' \
    '9 5 4194319 --sample 1024 --min-ply 32' '11 5 8388617 --sample 1024 --min-ply 45'; do
  set -- $spec; w=$1 h=$2 e=$3; shift 3
  if [ "$#" = 1 ]; then set -- --prefix ''; fi
  for mode in on cap; do sh "$R/build.sh" "$w" "$h" 1 "$mode" "$e"; done
  python3 "$R/oracle.py" validate "$w" "$h" "$@" --seed 20261202 --capped --independent \
      --candidate "out/pair-$w-$h-1-cap-$e/pairing_probe" --baseline "out/pair-$w-$h-1-on-$e/pairing_probe"
  "out/pair-$w-$h-1-cap-$e/test" --light
done
```

ASan+UBSan and assertions passed the 11x5 unit suite and the 1,024-position
independent sample: reuse the [sanitizer commands](README.md#reproduce-from-repository-root)
with `-DCAPPED_PAIRING=ON`, `LC_ALL=C`, and `--capped` for validation. For
TSan use the 9x5 two-worker build with both switches and history
`15762781688878672343301`. `printf '640210\n' | timeout 30
out/pair-7-6-1-cap-4194319/pairing_probe cancel` and the two-worker equivalent
both cancelled and then re-solved to +2. For a larger blind replication on
Klone use the [bounded one-node allocation](README.md#reproduce-from-repository-root),
building `on cap` instead of `off on`, and benchmark with `--modes on cap
--first-opening 6 --openings 12 --first-other 6 --others 2 --budget 45`.
