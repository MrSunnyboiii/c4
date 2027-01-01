# Wider boards: the reply bound transfers; the in-play speedup does not

**Yes, a four-column window can certify a wider position, but it cannot be
treated as a standalone board.** Four local heights plus the **total number of
outside holes** reproduce the full policy's segment masks exactly at width 5.
At width 7 this representation sometimes admits spurious attacks, but never
misses a real one. `-DLOCAL_REPLY=ON` enables one experimental upper bound
for widths 4-7 and heights 4-5, and for [width 5 at heights 6–8](../five/bench.md).
It is off by default. The original `FOUR_REPLY`,
TT key, move ordering, and definition of a strong score are unchanged.

On the two held-out 7x5 openings it cut 17.8% of recursive nodes and 7.9%
of elapsed solve time. On **12 held-out in-play positions** it cut 8.9% of
nodes, but took **88.84 vs 19.84 ms** including per-process initialization.
Even with the table ready it took **19.50 vs 18.85 ms**. Do not enable it by
default on the strength of the opening result. This is not an asymptotic claim.

## What is certified?

Start from [the four-column proof](../four/README.md),
`Position::four_reply_nonloss`, and the post-forced point in
`Search::static_search`. In [Allis's thesis](https://tromp.github.io/c4/connect4_thesis.pdf),
sections 2.2, 5.1-5.3 and 6.1-6.3 distinguish claiming an upper square
from denying *joint* ownership of two playable squares. Crucially, two good
responses to the same attack cannot be combined if they require different
moves. The certificate below fixes **one full-board response function**.
There is no choice of policy per segment or independent player in each window.

Let A move next and B be the defender, with columns numbered from 0. Let
`j = floor((W-2)/2)`. In this order:

1. If the **whole board** has even holes, `j` and `j+1` are both empty, and
   A opens either, B drops at the bottom of the other.
2. Otherwise B plays above A in the same column if it has room.
3. If A fills that column, B takes the first nonfull column. With odd
   height and even holes the priority is `0,W-1,1,...,W-2`; otherwise it
   is `0,...,W-1`. If A filled the last hole, there is no reply.

Parity in these tests is measured **before A's drop**; a full A,B turn
preserves it. In particular empty 5x5 starts with the cross disabled, unlike
empty 4x5. Every prescribed reply is a legal drop. To check who wins first,
`check.py::simulator` plays all legal A drops on actual two-color boards and
checks A's win **before** the reply or board exhaustion, then B's win before
the next A turn. It returns an actual attack sequence or no winning sequence.

The cheaper full-width reference (`four/policy.py::policy`) continues
fictitious play to exhaustion. For each height vector `u`, retain a bit per
segment `L` in `D[u]` if **some** A continuation avoids every future B drop
in `L`. With zero or one hole all bits survive. Otherwise OR, over each A
choice and its prescribed reply `q`, the child bits minus segments containing
`q`. The DAG increases filled cells by two. A segment containing an old B
stone cannot win; one missing from `D[u]` cannot win even **before** a reply:
after A owns the entire line, no later legal B drop could ever land in it.
Vertical lines are included.

For a nonvertical surviving line, consider the translated line one row below
in the **same four columns**. Each support must exist and either be B's
already, or be empty with ordinary same-column follow-up guaranteed if A
ever plays that support. In the latter case A cannot own both the support
and the square above it. Exclude the two special bottom holes while a cross
is possible. An A completion above four such supports therefore requires an
*earlier* B four. An existing A support is not evidence. The literal simulator
can certify more because B can win by other routes. Only the width-4
assumption that **one window covers every nonvertical line** needs replacing.

If every segment is blocked or preceded in this way, `V(A) <= 0`. Neither
the policy nor an observed draw supplies a lower bound. The solver returns
zero only as a fail-low in windows with `alpha >= 0`, after the existing
can-win, immediate/forced, pairing and capped-pair checks. No exact TT draw
or move is inserted by this rule.

## Projection and proof of inclusion

Use one window for each adjacent four columns. Assign a nonvertical segment
to its four columns; assign a vertical in column `x` to the window starting
at `max(0,x-3)`. For that window store its four **remaining** heights and
`k`, the sum of holes in the `M=W-4` outside columns. The local DAG stores
four direction masks, not a score or a movable independent subgame.

For every abstract state enumerate the effects of a real turn:

* **A drop.** Local remaining height is known. For an outside choice enumerate
  each possible remaining height `z` between `max(1,k-(M-1)H)` and `min(H,k)`.
  Decrement the corresponding local digit or the outside counter.
* **Cross.** Total holes are the four digits plus `k`. For a possible cross,
  check that A's column was completely empty (`z=H`) and test its mate.
  A local mate is exact. For an outside mate, subtract A's original outside
  height if applicable. If `t` outside holes remain to distribute and `m`
  *other* outside columns besides the mate remain, the mate's feasible
  heights are `[max(0,t-mH), min(H,t)]`. Emit the cross if `H` is possible;
  also emit the ordinary reply unless `H` is forced.
* **Follow-up / fallback.** If `z>1`, the ordinary reply is above A.
  Otherwise skip A's now-full column and scan the actual global priority.
  The first nonfull local column can receive the reply, and no later column
  can precede it. At an outside candidate with outside holes remaining, emit
  an outside reply. Continue scanning only if all those holes could fit
  in outside columns *after* that candidate. Thus a real fallback to a
  later local column is neither lost nor forced prematurely. An outside
  reply blocks no member of a local segment, but consumes an outside hole.

For any concrete layout with these digits, its actual attack, mate occupancy
and first available fallback satisfy the tests above. The chosen reply and
projected child are therefore included. At zero/one hole the base masks are
correct, including an unreplied last attack. Induction on remaining holes
gives `D_full` restricted to the window **subset of** `D_local`. The reverse
is unnecessary: successive abstract turns may use incompatible hidden
layouts. The support test uses the actual starting board and global cross
eligibility. Different abstract witnesses for different *attacking* lines
make rejection more conservative, never the fixed B policy more powerful.

With one outside column, `k` determines its height: projection loses nothing.
[Endpoint checks](endpoints.jsonl) verified **every segment at every height
tuple**, not just scores: 17 segments x 3,125 tuples on 5x4, 28 x 7,776 on
5x5, and 17 x 1,296 on the 4x5 control all matched. On 7x5 all 50 x 279,936
inclusions held; 172,569 tuples had at least one extra surviving endpoint
(638,529 incidences). Even the empty tuple retains a spurious horizontal in
row 1, columns 0-3 (zero-based); this is a raw mask difference, not a score.

**Smallest failure of deleting the outside column.** On 5x4 play `01323`.
Project each segment as above but pretend all omitted columns are full,
keeping the *real initial policy* (so the failure is not just a wrong initial
parity). This declares nonloss. Exact minimax says **+1**. Against the specified
reply policy A wins with the continuation `001101223344244`, ending at ply
20 on `(1,0),(2,1),(3,2),(4,3)`. Column 0 lies **outside** that diagonal.
When A fills column 0, B's fallback consumes the top of column 1; much later
filling column 2 sends B into column 4, leaving the final square to A.
Ignoring outside turns omits legal changes to who takes which square. The
sound model declines. `check.py counterexample 5 4` searches nonterminal
boards breadth-first, checking positive-score candidates against the solver
and the witness against independent minimax: none at ply 0-4; 1,070 boards
in the first failing layer. This minimality is for this shortcut and shape.

## How often is it useful?

Independent minimax is `research/pairing/oracle.py::Game.exact`: actual
occupancy, every legal child, stop at the first win; no production pruning,
normalization or reflection. On **every** state in the indicated subtree we
checked both builds' exact strong score and both returned moves' child
values, not equality of columns. We compared local and full-width scalar
bounds and the literal policy tree at every live root.

| Universe | States (live) | Literal policy nonloss | Full scalar / local | Local accepts, old rules decline |
|---|---:|---:|---:|---:|
| 5x4, all continuations of `04132041` | 15,484 (12,790) | 7,594 | 7,175 / 7,175 | 3,466 |
| 5x5, all continuations of `041320414230` | 25,043 (17,639) | 6,636 | 6,019 / 6,019 | 2,909 |
| 4x5, all continuations of `0011230011` | 1,384 (1,110) | 851 | 837 / 837 | 445 |
| 7x5, 120 seeded late boards incl. reflections | 120 (78) | 15 | 12 / 12 | 4 |

These raw acceptances include boards already solved by tactics. The control
also compared the original four-column bound at every live root. On 5x5 the
subtree includes 312 live one-hole positions that win on the final drop and
637 that draw; examples `041320414230001112224333` and `041320414230001112224334`.
Full enumeration of all reachable 5-wide positions was not attempted.

**Real search, in play only:** the instrumented build records visits just
after both old rules and only where the new zero bound could cut. In
`observe` mode search is unchanged; in `prune` mode below a successful proof
there are no descendants. Their node totals were checked against the
uninstrumented builds. Literal and cheap counts are offline replay of the
same original tree, not separate pruning prototypes.

| Shape | Original attempts | Literal would cut | Local would cut | Cheap support-only would cut | After pruning: attempts / cuts |
|---|---:|---:|---:|---:|---:|
| 5x4 | 1,144 | 313 | 280 | 231 | 682 / 36 |
| 5x5 | 4,105 | 387 | 297 | 149 | 3,701 / 125 |
| 7x5 | 112,636 | not run on trace | 6,667 | 5,179 | 103,711 / 2,429 |

The **cheap sufficient condition** uses the same policy but only the translated
support test for nonverticals. Reject an immediate A win. A future vertical
four would then need two consecutive new A stones above the old stack;
the lower is answered directly above. The only exception is a bottom cross
in a previously empty column: A might take both bottom cells, but not the
third as well, so cannot form a vertical four there. This condition needs no
height table. The offline counts test its coverage, **not** its runtime.

Cutoffs come late on the wider board: of the 6,667 opportunities, 10 were at
plies 15-19, 699 at 20-24, 4,112 at 25-29 and 1,846 at 30+. The corresponding
actual cuts on the pruned tree were 8, 325, 1,397 and 699. On the 5x4 baseline
171 of 280 were at plies 10-14; on 5x5, 278 of 297 were at ply 15 or later.
See [counts.csv](counts.csv) and [observe.csv](observe.csv) for per-ply,
per-position counts. A new cutoff need not save a large subtree.

## Matched performance and cost

Release `-O3 -DNDEBUG`, GCC 13.3, Linux on AMD EPYC 9V74, one worker, no
book/table file, both old pairing flags on, same 262,147-entry TT (2 MiB +
32 bytes allocated). Each timing starts a fresh process, cold TT, three
interleaved repeats; cells are **nodes / milliseconds**, medians per case
then summed. The solve clock excludes process/TT allocation and best-move
extraction; [timing.csv](timing.csv) includes process time too. Separate
`ready` runs initialize only the policy table before the clock; they do
**not** warm the TT. Small timing differences are noisy.

| Shape / suite | Baseline cold | Local cold | Baseline / local ms, table ready |
|---|---:|---:|---:|
| 5x4 empty | 3,525 / 2.48 | 1,095 / 1.52 | - |
| 5x4 two openings | 6,454 / 1.53 | 2,199 / 1.34 | - |
| 5x4 twelve in play | 897 / 1.37 | 498 / 5.11 | 1.56 / 1.37 |
| 5x5 empty | 56,973 / 11.31 | 23,065 / 6.07 | - |
| 5x5 two openings | 40,719 / 8.10 | 20,250 / 6.20 | - |
| 5x5 twelve in play | 3,096 / 2.40 | 2,705 / 10.66 | 2.53 / 2.29 |
| 4x5 empty | 2,504 / 0.52 | 1 / 0.13 | - |
| 4x5 two openings | 4,818 / 1.05 | 778 / 0.44 | - |
| 4x5 twelve in play | 1,133 / 1.36 | 372 / 1.58 | 1.16 / 0.96 |
| 7x5 empty | 2,930,046 / 654.57 | 2,289,911 / 576.12 | - |
| 7x5 two openings | 12,107,112 / 2,681.54 | 9,951,916 / 2,470.22 | - |
| 7x5 twelve in play | 81,754 / 19.84 | 74,458 / 88.84 | 18.85 / 19.50 |

The original `FOUR_REPLY` control had identical nodes on all 15 timed 4x5
cases. Openings are `floor(W/2)` and `01`; the latter alone took 10,547,862
vs 8,707,911 nodes on 7x5, score +1. In-play roots were generated blind
using a separate seed, excluding already-terminal and immediately tactical
roots. The 7x5 set had eight wins, one draw and three losses; none of its
histories or reflections was a history prefix in the earlier 7x5 opening-book
train/holdout games. All timed best moves were also checked by a baseline
child solve. **No unfinished cases** in the recorded runs (405 cold and
288 table-ready processes, 3 s per process including warm solve and move
check; same 3 s budget per counting run).

| Shape | Table bytes | Median first initialization (ms) | Live RSS KiB, base / initialized |
|---|---:|---:|---:|
| 4x5 | 20,736 | 0.125 | 6,052 / 6,084 |
| 5x4 | 100,000 | 0.318 | 6,040 / 6,136 |
| 5x5 | 248,832 | 0.691 | 6,064 / 6,092 |
| 7x5 | 1,327,104 | 8.699 | 6,036 / 7,364 |

Bytes are exactly `16*(W-3)*(H+1)^4*((W-4)*H+1)`; masks are four 32-bit
words per entry. One-time construction is thread-safe and lazy. Queries
need column heights, four global direction tests and up to `W-3` table
rows. RSS is from `/proc/<pid>/status` after TT clear and a terminal probe,
not a subtraction of inherited process high-water marks. See [init.csv](init.csv),
[memory.csv](memory.csv), and [ready.csv](ready.csv). The fixed TT does not
hide the extra table. No scaling claim for optimal play follows.

## Reproduce

From the repository root, Python 3.12, GCC with C++20, GNU/Linux:

```sh
for shape in '5 4' '5 5' '4 5' '7 5'; do
  set -- $shape
  for m in base on profile; do sh research/wide/build.sh "$1" "$2" "$m" || exit; done
  g++ -O3 -DNDEBUG -std=c++20 -DC4_BOARD_WIDTH="$1" -DC4_BOARD_HEIGHT="$2" \
    research/wide/endpoints.cpp -o "out/wide/$1-$2-endpoints" || exit
done
sh research/wide/build.sh 4 5 four
for shape in '5 4' '5 5' '4 5' '7 5'; do
  timeout 180 python research/wide/check.py check $shape || exit
  timeout 120 python research/wide/check.py endpoints $shape || exit
done
timeout 180 python research/wide/check.py counterexample 5 4
for action in init memory timing ready counts; do
  python research/wide/bench.py "$action" > "research/wide/$action.csv" || exit
done
python research/wide/observe.py > research/wide/observe.csv
python research/wide/summarize.py
```

Equivalent normal project build (no instrumentation):

```sh
cmake -S . -B out/wide/cmake -DCMAKE_BUILD_TYPE=Release -DMODE=DEBUG \
  -DBOARD_WIDTH=5 -DBOARD_HEIGHT=5 -DNUM_THREADS=1 -DNUM_TABLE_ENTRIES=262147 \
  -DODD_HEIGHT_PAIRING=ON -DCAPPED_PAIRING=ON -DLOCAL_REPLY=ON
cmake --build out/wide/cmake --target pairing_probe test -j2
out/wide/cmake/test --light
printf '%s\n' - 041320414230001112224333 | out/wide/cmake/pairing_probe verify
```
