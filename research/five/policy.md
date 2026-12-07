# Five columns: which *single reply* works?

**Empty-board result for this family:** the second player can guarantee
nonloss at every even height. No fixed policy in the discovery family
guarantees first-player nonloss after an opening at heights 4, 5 or 6.
None guarantees second-player nonloss on the empty 5×5. These negatives
are about strategies, not minimax values. An additional in-play positive
result: after `13` or its reflection `31`, the first player has a nonloss
strategy at **every odd height ≥5**.

## What was searched

`0..4` are columns. A is the player **about to move** at the position under
test; B is the policy player. Thus testing a child of the empty board
**swaps roles**. Number rows from one in proofs, zero in CSV geometry.

We generalized `research/four/policy.py` to **five actual heights**, all
coordinate-enumerated four-segments (including both four-column windows)
and one legal reply even when A fills a column. Strategies have a matching
of zero, one or two disjoint column pairs and a permutation of all five
columns. If A plays in a paired column and both members were empty, B
takes its mate's bottom. Otherwise reply above A, if possible; otherwise
take the first nonfull column in the permutation. End if no hole remains.
Priority can deliberately reserve the center or an edge until last; it
isn't a pass in a fifth column ignored by a local window. Unused crossings
are tested against **actual heights**, not against holes invented by
restarting the strategy at a child.

[policy-discovery.csv](policy-discovery.csv): all `(1+10+15)×120 = 3,120`
strategies per height. Each root/opening field is the **number of surviving
targets**, zero being a certificate. In fictitious play to exhaustion,
`D[u]` is the union, over all A choices, of the successor `D[v]` minus
segments containing B's reply. Zero/one hole leaves every segment
avoidable. The table exactly identifies which segments can avoid *future*
B stones, not whether A wins first. Remove segments containing an old B.
Also discard a horizontal/diagonal line if every support directly below
its cells is old B or is empty and cannot be a still-available cross.
Conditional on A owning the upper, an ordinary empty support must have
become B (otherwise A got the support, B answered above). Four such
supports form an earlier B win in the same four columns. No race shortcut
for verticals. If no target survives, an earlier B win or draw is forced:
`V(A) ≤ 0`, not necessarily zero. A B reply after A already completes a line
cannot invalidate this proof: no future B stone can enter the completed line.

Independently, [policy-play.cpp](policy-play.cpp) tries every A move and
**terminates immediately at the first win of either color**, no segment
pruning, no minimax defender or tactical overrides. Iterative deepening
returns a shortest legal loss of the given policy, or exhausts it. Its
sentinel-column key is injective: the highest set bit of each column is
the height header, with A stones below. The defender stones are then the
other occupied cells. The table is cleared between depths. The scalar
coordinate replay checked every losing transcript.

| H | Empty scalar passes / actually nonlosing | After openings 0 / 1 / 2, actual nonloss policies | Fewest surviving targets, empty / 0 / 1 / 2 |
|---|---:|---|---|
| 4 | 32 / 32 | 0 / 0 / 0 | 0 / 4 / 2 / 2 |
| 5 | 0 / 0 | 0 / 0 / 0 | 2 / 2 / 1 / 2 |
| 6 | 32 / 32 | 0 / 0 / 0 | 0 / 4 / 2 / 2 |

Reflection covers openings 3 and 4 (reflect the **entire** policy).
[policy-play.csv.gz](policy-play.csv.gz) has 37,440 records, columns
`H,prefix,pairs,priority,shortest_full_history_or_-,cumulative_unique_visits`.
All 32 even winners use a **single** `12` or `23` pair. Not every priority
works. With outer pair `01`, priority `01234`, `1022334` wins for A on
the right window: A owns bottoms 1..4. With no cross, `0011223` wins on the
left. Middle pair `12` with outer reserve priority `04132` loses on 5×4 to
`00001211142244433`; with `12034`, it cannot lose. On 5×5 even the latter
loses to `0000011111222233233`. Preplay center `2`, then cross pairs `01.34`
with `01234`: `201001122343` is a real second-player win on 5×5 and 5×7.
Both pairs cross, the three B bottoms do not make a four, and A completes
row 2. These histories refute the prescription, not the preplayed move.

[policy-frozen.csv](policy-frozen.csv) fixes the parity candidates, controls
and one-drop least-survivor choices using heights 4–6 only (lexical ties).
[policy-holdout.csv](policy-holdout.csv) tests precisely those choices on 7
and 8; it is **not** a new permutation sweep. On 8 the sole tested success
is the middle pair with own overflow; on 7 that same policy loses to
`0000000111222222211133133`. All 14 failed holdout cases have replayed
losses. The separate `133` transfer below tests its own induction bases.

**Why window-local choices conflict.** The left window might pair `01`, the
right `12`. On a first A drop in column 1 they demand 0 and 2 at the same
time. The full-five middle-pair strategy below is a different joint plan.
A legal live fork is `11223`: the two windows require 0 and 4 respectively
and B has no win. Colors matter even if a single nonlosing response exists:
on 5×4, `0004112` and `0101042` both end in the same A drop 2, heights
`(3,2,1,0,1)`. To avoid losing B **must** reply 3 (draw), respectively 0
(win +1); every other reply is worth −6. This is a genuine conflict for
a universal height-and-last-drop policy on arbitrary positions, not a
refutation of a height-indexed *sufficient* test that also examines colors.
Independent move values in [policy-conflict.csv](policy-conflict.csv).

**A decline isn't a loss.** On 5×4 after `00100`, `12/12034` leaves one
descending diagonal geometrically unblocked. Its actual first-win tree has
no A win, by both searches. Conversely, after `0102` this policy certifies
at 5×4 but **loses** at 5×6 to `01022222211133333` (ascending diagonal
starting in column 0, row 2). Thus a width-five upper certificate at one
height does *not* automatically lift by two, even at a legal four-drop
prefix, with the matching, priorities and height parity unchanged.
See [policy-cases.csv](policy-cases.csv).

## Mathematical bounds and extension

**Empty, H even: `V(first) ≤ 0`.** This specializes Victor Allis,
[*A Knowledge-Based Approach of Connect-Four*](https://tromp.github.io/c4/connect4_thesis.pdf)
(1988), §2.2, not a new game-value theorem. Take pair `12`, priority `12034`.
Outside it (columns `0,3,4`) every A drop on an odd row is immediately
answered above; even H means no overflow from them. Within the pair, cross
once on the bottom, then ordinary replies put B on every odd row ≥3 in each
column until the first A ceiling drop. At that moment the other column has
odd nonfull height (after the cross both heights are odd and ordinary turns
add two), so overflow into it is legal. Its remaining capacity is now even:
no further overflow. B therefore owns at least one of the two cells in
every odd row, including row 1; the column exhausted first suffices for
rows ≥3. This reasoning can be read on a fictitious full continuation.
Every horizontal window contains both middle-pair members and a regular
column, excluding odd and even A horizontals respectively. In window 0..3
the regular columns 0 and 3 have opposite column parity; in window 1..4,
columns 3 and 4 do too. Each diagonal alternates row parity across these
regular columns, so one required even-row square is B. Vertically A cannot
run four: except at the bottom cross or ceiling each A stone is immediately
capped. Hence A cannot win first. **Not a lower bound**: a first-player
move must independently have a nonpositive child value to prove nonloss.

**Odd in-play lower bound.** An adaptive prefix screen tried *all* two-
and three-drop positions at H=4,5,6, the 26 matchings and 12 predetermined
orders, retaining the first passing plan for each position
([policy-switch.csv](policy-switch.csv)). At H=5 after `133`, `01.24/34201`
certifies nonloss for X, who has just moved. Pair `01` can no longer cross;
pair `24` can. Mirroring gives the same conclusion for `311`. The table
passes at **5, 7, 9 and 11**. These four finite scalar checks suffice:

1. At `133` A=O has only one old stone at (3,row 1), already capped by
   X. Every future A below the ceiling is immediately capped except a
   first bottom cross. Thus no A vertical four. Any nonvertical target not
   already ruled out by the support test has a cell on row 1 or 2 (all
   higher supports are ordinary empty cells or old B); its top is ≤5.
2. Consider a full fictitious play at H+2 where future B avoids such a
   target, for H≥11. In *each* of the five columns the band `6..H+1` has
   H−4≥7 cells, all below the ceiling. It contains a complete ordinary
   same-column A,B turn. Otherwise only its last cell could be A; only
   its first cell could be a same-column B answering below the band.
   Any other B must be an overflow from exhausting another column, at
   most four in this column over the **entire play**. Bottom crosses
   cannot contribute here. This accounts for at most six cells.
3. Erase one such whole turn in each column, shifting what was above down
   two. Before erasure, any retained move before its column's chosen turn
   has post-height ≤H−1; after the deletion, fullness agrees since both
   board height and accumulated column height dropped by two. Thus the
   shorter replay agrees on A ceiling status, fallback availability, and
   empty/mate checks. No target, support, or original stone was deleted.
   A surviving tall target would survive the shorter avoidance test; its
   identical support/old-color test would also fail there, contradicting
   the short certificate. Induct on odd H from 11. This lifts this
   **certificate**, not minimax scores, deadlines, or arbitrary transcripts.

Therefore `V(133) ≤ 0`, so `V(13) ≥ 0` by choosing 3, at every odd H≥5,
and symmetrically for `31`. `13` is only **one** second-player answer to
the opening `1`; the quantifier over all answers needed for a lower bound
after opening 1 (and hence at the root) is missing. In the 12-order prefix
screen only `133` and `311` passed at odd H=5. At even H, 12 two-drop
prefixes but **no** three-drop prefix passed. We do not negate declines.

The band argument accounts for the fifth column (+1 possible overflow
versus width four); simply removing the top two rows need not work. The
live 5×6 `12/12034` prefix `12 11 11 00 12` projects to `12111002` on 5×4:
after `12111` B must play 2 but the projected next drop is 0. Deleting
adjacent-in-time whole turns away from the important geometry is essential.

## Reproduce from repository root

```sh
R=research/five
mkdir -p out/five
g++ -std=c++17 -O3 -Wall -Wextra "$R/policy-play.cpp" -o out/five/policy-play
python "$R/policy.py" 4 5 6 > "$R/policy-discovery.csv"
python "$R/policy-check.py" play | gzip -n > "$R/policy-play.csv.gz"
python "$R/policy-check.py" check
python "$R/policy-switch.py" 4 5 6 > "$R/policy-switch.csv"
python "$R/policy-check.py" holdout > "$R/policy-holdout.csv"
python "$R/policy-cases.py" > "$R/policy-cases.csv"
python "$R/policy-conflict.py" > "$R/policy-conflict.csv"
```
