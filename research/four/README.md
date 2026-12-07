# Four columns: certify a reply, not a transposition

Follow-up: [projecting the reply policy onto four-column windows of wider boards](../wide/README.md).

**Result.** On four columns the responder can rule out a win from the empty
board at every height `H >= 4`. At **odd** heights `H >= 5` there is also a
first-player nonloss certificate, after either inequivalent opening. Thus the
empty board and **each opening move** draw at these odd heights. At even
heights the construction gives only the empty-board **upper** bound. The
strong searches at heights 4, 6, 8 and 10 returned draws; this is not a proof
of the missing lower bound at every even height. In-play positions can win or
lose at *either* parity.

The prototype uses the same certificate on arbitrary nonterminal positions,
not a table of opening scores. It is off by default, confined to 4x4 through
4x10, and does **not** change `Position::hash`, move ordering or book data.

## Why search grows

At the starting revision `9c4804b87720ecb9388b1716c695948353daf161`,
`Position::hash` retains column headers, recolors stones marked dead in **all
four** directions to the mover, then takes the smaller horizontal reflection.
It does not recolor the board used for play. In `Search::static_search`, after
immediate wins have been excluded, a drop below an enemy completion is unsafe.
Two playable threats, no safe move, or a block that gives away the square
above loses in two. Otherwise follow the forced block or sole safe drop;
negation depends on the actual turn after the chain. Only then do we reach
the [reply-pair](../pairing/README.md) and [capped-pair](../pairing/cap.md)
upper bounds. Neither fewer legal columns nor an upper bound of zero alone
gives an exact draw.

The empty-board baseline needed 1,378 / 2,504 / 26,664 `negamax` calls at
heights 4 / 5 / 6. Of 1,378 / 2,556 / 27,278 actual hash requests,
232 / 1,396 / 23,668 were at ply 12 or later. More rows leave many more
deep, still-branching positions before tactical resolution; the increase is
not explained by branching at the empty board. Existing pairing loses much
of its leverage even before these transpositions:

| Empty 4xH | Odd holes (regular plan skipped) | Even: vertical rejection | Even: unmatched line | Even: accepted, no cut | Even: cuts | Cap calls / cuts |
|---:|---:|---:|---:|---:|---:|---:|
| 4 | 1,654 | 0 | 585 | 648 | 195 | 150 / 58 |
| 5 | 2,926 | 428 | 1,160 | 629 | 317 | 640 / 257 |
| 6 | 33,091 | 1,046 | 13,133 | 10,167 | 2,665 | 7,910 / 1,635 |

These are post-forced visits, not unique positions. On 4x6 the parity and
unmatched buckets account for 197,123 and 175,245 **inclusive** downstream
nodes respectively (ancestors overlap). A separate replay of the actual
4x6 cold hash trace found 8,799 visits with no defender completion to cap,
2,100 with no eligible cap, and 805 where the cap failed the race or vertical
test. The new proof covers 3,433 / 869 / 170 of those respectively, and
862 previously unmatched regular-plan visits. See [profile.csv](profile.csv)
for every measured root and [diagnostics.txt](diagnostics.txt) for reasons.
A proof at a visited position need not cut the window or save its entire subtree.

## One strategy, many blocked segments

Victor Allis, [*A Knowledge-Based Approach of Connect-Four*](https://tromp.github.io/c4/connect4_thesis.pdf),
1988, sections 2.2, 5.1-5.3, 6.1-6.2 and 10.1: a reply in a different
playable column can deny joint ownership of two squares; a same-column reply
can reserve the upper square. Two individually valid rules can demand
incompatible replies. In particular the small even-board argument is a
**second-player nonloss**, not by itself an exact draw or an odd-height rule.
We check **one policy for all lines**, rather than picking the best answer
independently for each threat.

Let A attack, B reply. Continue a fictitious play to exhaustion, ignoring
wins for the moment. On an A drop in `x`:

1. In the even-hole policy only, if both special columns are empty and `x`
   is one of them, B takes the bottom of the other. Special columns are
   `(0,1)` at even heights and `(1,2)` at odd heights.
2. Otherwise play immediately above A if possible.
3. Otherwise `x` is full: take the first nonfull column in priority order.
   Order is `0,3,1,2` in the odd-height even-hole policy; `0,1,2,3`
   otherwise. No reply is needed if A filled the board.

Every reply is a legal drop. Paired turns preserve the parity on which the
policy was selected. Rule 3 is a real move, not a pass. It is why this
policy needs neither an even number of holes nor a preexisting defender threat.

**Tabulation.** Index by the four heights `u`. For each direction keep one bit
per segment endpoint. `D[u]` contains segment `L` iff **some** continuation
never places a future B stone in `L`. At zero or one hole all segments survive.
For each legal A drop determine B's fixed reply `q` and resulting heights `v`;
OR together `D[v]` minus the segments containing `q`. Heights strictly
increase, so reverse radix order is topological. This recurrence is exact
for the policy, not for minimax. Already occupied cells are checked separately:
if B already owns a member of `L`, or `L` is absent from `D[u]`, A cannot
acquire all its remaining holes. Once A owns a whole segment no *later* reply
can ever land in it. Thus this test does not accidentally allow a block one
turn after a win. The vertical direction gets exactly the same test; no
assumption that all vertical threats are immediately playable.

**Precedence.** Every horizontal or diagonal four spans all four columns.
If A could own such a line strictly above another four owned by B in the
same columns, B must already have won when A completes it. For each of the
four cells test its immediate support. A previous B support suffices. An
initially empty support also suffices *conditional on A owning the cell
above*: an A move into the support must be answered directly above it.
The support cannot be at the ceiling. Exclude both special bottom holes
when the crossing reply is still available. Never infer B ownership of an
old A stone. Only if **all four** supports qualify do we discard the line.
This is a race test, not a claim that either player necessarily fills that
line. Vertical lines are never discarded by this shortcut.

If no A line remains, B cannot lose, hence **`V(A) <= 0`**. A valid policy
can miss earlier B wins; it does not predict a loss date. The solver only
cuts a nonnegative-alpha window after existing checks, without inserting an
exact TT value. The precomputation contains no colors, score or move values.
It costs `32*(H+1)^4` bytes once per process (468,512 bytes at H=10), in
addition to the unchanged TT. Per query: four trailing-zero counts for
heights, one table row and direction-wise bit operations. On the 910 live
4x6 positions in [cost.csv](cost.csv), 10,000,900 warm-array evaluations
took 61.4 ms vs 1.88 ms for a scan/checksum control, about 6 ns extra per
evaluation, **not** a whole-search cost estimate.

### Empty-board proof and adding two rows

[roots.csv](roots.csv) is the finite certificate base, generated by
`policy.py roots` using coordinate segments rather than production shifts.
Every empty test at H=4 through 11 passes. At odd heights the one-drop board
`1` also passes for the *new* attacker (second player), using no cross and
priority `0,1,2,3`. For `0`, use no cross and `0,1,3,2`; the production
policy does not try this alternate priority. Reflection covers `2,3`.
The empty policy gives `V(first) <= 0`, and the child policy gives
`-V(child) >= 0` for that particular opening. These are independent
strategies, not simultaneous prescriptions. The even-height child tests
decline; do not negate a declined certificate.

Here is why the finite base suffices for **these initial positions**. Number
rows from 1. A cannot acquire four successive future cells in a column:
except for the bottom cross and the top, every A stone has a B reply directly
above it. The one preplayed stone, if present, belongs to B. Any nonvertical
line not already discarded by the support test touches row 1 or 2, so ends
no higher than row 5. Its initial holes, existing colors and support test do
not change under extension. Keep height parity and column priorities fixed.

Suppose a fictitious full play at height `H+2` avoids B on such a dangerous
line, where `H >= 10`. In **each** column consider rows `6..H+1`, at least
six cells strictly below the new top. This band contains an ordinary
consecutive-in-time A,B same-column pair. Otherwise only its last cell could
be A; only its first cell could be a same-column B answering below the band.
All other B entries must be overflow replies from exhausting *other* columns,
at most three per column in the entire play. That accounts for at most five
cells, a contradiction. Cross replies are below this band.

Erase one such two-move turn per column, closing up the holes. This is a legal
transcript of the **same policy** at height H: before a deleted pair its
column had at most `H-1` stones; afterwards the reduced height is the former
height minus two. In particular full/nonfull decisions at every retained
turn agree, including whether the A drop fills the column. Empty/special-base
tests also agree, and the priority fallback sees the same available columns.
Nothing at or below row 5 was deleted. We have constructed a short-board
play avoiding B on the same line, contradicting the short-board certificate.
Induct in steps of two from H=10 and H=11 respectively. The argument
transfers the empty upper bound on both ladders and the one-drop bounds on
the odd ladder; it does **not** transfer arbitrary in-play scores, deadlines
or full minimax trees.

## Same remaining game? Yes for full hole families

Use four heights, side to move, and for **each color** the *set of sets* of
remaining holes of segments with no opposing stone. Deduplicate identical
sets; do not union them. An empty member means a completed win; a family
with no members is a different thing. Heights determine filled cells by
gravity, legal drops, full board and absolute ply. Test wins before full
draw. Compare native descriptions or reflect the **entire tuple**, including
both families, by `(x,y) -> (3-x,y)` and take the lexicographic minimum.
A stored column maps back by `3-c` only in the reflected orientation; take
native on a tie. Children may pick a different canonical orientation.

For a legal drop at `q`, increment that height. In the mover family erase
`q` from each member; in the enemy family discard every member containing
`q`; then switch turn (swap families when stored relative to turn).
Re-deduplicate. Blocked segments never become unblocked, so these are all
and only the child obligations. By induction under **every** continuation,
equal descriptions preserve legal moves, first terminal event, winner and
absolute winning ply, hence the strong score and all optimal move values.
No drop, including a drop outside every remaining set, is deleted. This is
a congruence argument, not inference from equal sampled scores.

[keys.csv](keys.csv) gives counts **at each ply** on the enumerated subtrees
and on every `Position::hash` call of a real one-worker cold empty solve
(no warm solve or move extraction in the trace). `extra_keys` counts distinct
`(description,key)` incidences minus descriptions; `split_keys` subtracts keys
instead. `nonfirst_visits` counts visits under a key other than the first key
seen for that description, not repeated visits to the very same key. These
are potential reuse opportunities, **not** extra TT hits. All 4x4 positions:
43,697 production keys, 19,932 descriptions, 26,267 excess incidences and
2,502 splits, including terminals. For example a full board has one production
key but can be a draw or a last-drop win; the solver handles terminals before
the TT. Don't assume one partition globally refines the other.

| Empty search | Hash requests | Existing keys | Extra distinct keys merged | Nonfirst visits | Visits newly covered by policy |
|---|---:|---:|---:|---:|---:|
| 4x4 | 1,378 | 1,199 | 166 | 189 | 335 |
| 4x5 | 2,556 | 2,228 | 205 | 237 | 707 |
| 4x6 | 27,278 | 22,632 | 4,636 | 5,992 | 5,551 |

The lossless description **was not made a TT key**. Many merges are late:
on 4x6, ply 18 alone contributes 1,444; through ply 11 there are only 34.
The current table requires a compact, identity-checked key; hashing a
variable-length family into that field without collision handling would
invalidate the proof. The policy can instead cut previously unvisited
branches, including the root, with one bounded lookup.

**Minimal 4x4 witnesses** (zero-based histories; minimal by ply or maximum
ply of the pair, over the searched reachable states):

| Shortcut or effect | Witness |
|---|---|
| Genuine extra merge after normalization | `000333` and `030330`: same reflected description, different production keys 328749 and 361516. |
| Union of holes per color, even retaining heights | `012` vs `102`: identical unions, exact values 0 vs +1. |
| Drop heights, retain color families and turn | `0000113113` vs `0000331331`: native legal columns `{2,3}` vs `{1,2}`. |
| Treat an inert drop as free | `00011331`: column 3 touches no obligation, but changes a draw into a move worth -2. |

## Matched Release measurements

Each cell below is **nodes / elapsed milliseconds**. Each root starts in a
fresh process with a cold TT; the solve clock includes first-use policy-table
construction but not process startup, TT allocation/clear, warm solve or move
extraction. [measurements.csv](measurements.csv) also records total process
wall time. Three repetitions, alternating build order; median per case. For
multiple roots, sum the per-case medians, not the speedup ratios. Machine:
AMD EPYC 9V74, Linux, GCC 13.3.0. Submillisecond timings are noisy.

| H | Empty baseline | Empty policy | In-play baseline | In-play policy |
|---:|---:|---:|---:|---:|
| 4 | 1,378 / 0.280 | 358 / 0.436 | 64 / 0.207 | 10 / 0.248 |
| 5 | 2,504 / 0.587 | 1 / 0.120 | 994 / 0.419 | 269 / 0.425 |
| 6 | 26,664 / 5.221 | 6,245 / 1.441 | 1,945 / 0.523 | 587 / 0.587 |
| 7 | 36,343 / 6.799 | 1 / 0.238 | 19,965 / 4.176 | 9,111 / 3.093 |
| 8 | 312,833 / 62.612 | 72,414 / 15.663 | 45,994 / 9.471 | 10,686 / 4.167 |
| 10 | 3,574,715 / 690.920 | 768,524 / 170.446 | 474,426 / 94.497 | 126,854 / 30.418 |

In-play here **excludes the two single-drop test cases**: histories `001123`,
`00010`, `010101`, `001010221`, `112201020`, plus `312010213`,
`023123033121`, `001123001123` on transfer boards. The two single-drop
roots `0` and `1` on 4x10 totaled 6,185,880 / 1,202.211 ms baseline vs
1,218,695 / 266.551 ms with the rule. Individual scores, returned columns
and times are in the CSV. Strong scores and baseline child values agree,
not necessarily the column chosen on ties. **No unfinished cases:** all
342 timed processes, including all 66 at 4x10, finished within the fixed
5 s per process (cold + warm + move extraction/verification).

One node on the odd empty boards does not mean the table cost nothing:
`nodes` counts recursive `negamax` entries, not static proofs or the
height-table initialization. On cheap in-play suites at heights 4-6, fewer
nodes did **not** buy lower elapsed time. The tall-board reduction holds
away from the root, but these timings do not establish a new asymptotic
growth rate for general positions.

## Validation and reproduction

The independent oracle is the existing `research/pairing/oracle.py::Game`:
actual row-major two-color occupancy, coordinate-enumerated lines, first-win
termination, all legal children, memoized minimax, no pruning, symmetry or
normalized key. [check.py](check.py) compares both binaries' strong scores
and the **child value** of each returned move independently. The score at
a win ending on ply `t` has magnitude `1+floor((4H-t)/2)`. Every live 4x4
drop also had its algebraic description transition checked (304,574 edges).

| H | Independent comparison universe (180 s cap per run) | States | Loss / draw / win | New policy nonloss / old rules declined |
|---:|---|---:|---:|---:|
| 4 | All reachable, including terminals | 161,029 | 32,234 / 90,120 / 38,675 | 82,657 / 43,975 |
| 5 | Entire subtree `001123`, including root | 31,168 | 7,696 / 15,462 / 8,010 | 14,924 / 7,132 |
| 6 | Entire subtree `001123001123`, including root | 4,563 | 1,023 / 2,495 / 1,045 | 2,291 / 1,194 |
| 7 | 128 seeded late positions including mirrors | 128 | 36 / 46 / 46 | 46 / 20 |
| 8 | 128 seeded late positions including mirrors | 128 | 56 / 34 / 38 | 28 / 22 |

No whole-game enumeration is claimed above 4x4. The sampled 7/8 oracle
evaluated 4,562 / 5,556 distinct states including continuations. See
[checks.jsonl](checks.jsonl) for ties (51,891 on 4x4), immediate wins,
losses in two and alternative optimal moves. `010101` wins immediately;
`112201020` loses in two at every measured height. `001010221` loses on
4x4 but **wins** one row taller. All sampled bounds were also compared to
the scalar policy, independent of the production direction masks.

Run from the repository root on GNU/Linux with Python 3.12 and GCC 13.
`base` and `on` are matched Release `-O3 -DNDEBUG` builds, one worker,
262,147 table entries (+1 allocation slot, 2 MiB + 32 bytes), both existing
pairing flags on, strong solve, no book or saved table. `profile` is separate;
GNU ld wrapping records actual hash calls only when `FOUR_TRACE` is set.

```sh
for h in 4 5 6 7 8 10; do
  for m in base on; do sh research/four/build.sh "$h" "$m"; done
done
for h in 4 5 6; do sh research/four/build.sh "$h" profile; done
for h in 4 5 6 7 8; do timeout 180 python research/four/check.py "$h" || exit; done
python research/four/policy.py 4 5 6       # policy discovery
python research/four/policy.py roots       # finite bases for the lifting proof
python research/four/keys.py > out/four/keys.csv 2> out/four/diagnostics.txt
python research/four/measure.py --profile > out/four/profile.csv
python research/four/measure.py > out/four/measurements.csv
python research/four/measure.py --summary out/four/measurements.csv
python research/pairing/oracle.py emit 4 6 --sample 1024 --seed 41603 | out/four/6-on cost-four
printf '%s\n' - 1 0 112201020 | out/four/5-on verify
```

Equivalent project build:

```sh
cmake -S . -B out/four/cmake -DCMAKE_BUILD_TYPE=Release -DMODE=DEBUG \
  -DBOARD_WIDTH=4 -DBOARD_HEIGHT=6 -DNUM_THREADS=1 -DNUM_TABLE_ENTRIES=262147 \
  -DODD_HEIGHT_PAIRING=ON -DCAPPED_PAIRING=ON -DFOUR_REPLY=ON
cmake --build out/four/cmake --target pairing_probe test -j2
out/four/cmake/test --light
```
