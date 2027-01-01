# Proofs and precise contracts

All results start at legal nonterminal positions. A moves, B replies.
At every drop test a four **before** checking exhaustion or replying.
If a win leaves `r` holes, the magnitude is `1 + floor(r/2)`. Earlier
wins and later losses are better. Zero denotes a draw.

## A. Absorbing goals and renaming chains

For each color form the family of sets of holes in fours with no enemy
stone. Under any future partial coloring that color has a win iff its
added stones contain a member. Consequently keep only inclusion-minimal
members: these define exactly the same monotone predicate on **every**
prefix. This is stronger than deduplication. The empty set means already
won; an empty family means cannot win. A drop removes the cell from own
members and kills enemy members containing it; absorb again, swap roles.

Index each remaining column bottom to top from depth zero. Preserve chain
lengths, not x coordinates or original heights. Any bijection of equal-length
chains carrying both families transports every legal move prefix in both
directions, including the first win and final draw. Induct on the number
of drops, removing exactly the selected chain head. For identical total
capacity this preserves strong scores and maps **all** optimal columns.
The same proof works across geometries with equal holes; absolute ply
itself is preserved only if board areas agree. No assertion about the
historical coordinates of the winning stones.

## B. A bank of passes, and a sharp parity interval

A chain absent from **both** reduced families can never affect a goal.
Collect all such chains' lengths into `k`. When positive, exactly one
abstract pass action consumes one unit and changes the turn. Any such
action lifts to **any** nonempty bank column and vice versa. This is a
two-way simulation preserving first terminal events, ply, value and all
move values after expansion, not equality of labeled trees or path counts.
An inactive head over which an active cell waits is **not** a bank.

**Theorem.** Adding `2d` bank cells without changing the active game
preserves WDL. For decisive results the new magnitude is between the old
magnitude and that plus `d`, inclusive.

Either side can simulate its old strategy. Distinguish the extra passes
as pairs, treating the opponent's first pass while extras remain as extra;
answer it immediately with its mate. Own prescribed old passes use the old
budget. At every return to simulation the active state, old budget and
side to move agree. The extra pair cannot win or interrupt a live game.
After an old full draw only neutral passes remain. Thus either side's
nonloss guarantee transfers. With optimal decisive distance `t` in the
short game, the winner can finish by `t+2d` and the loser can prevent a
finish before `t` (or avoid losing). Substitute these two bounds into the
score with `2d` more initial holes. Both endpoints occur, see
[witnesses](COUNTEREXAMPLES.md). The interval is reusable across positions;
parity alone is not a strong TT key. This proof requires no fixed width.

## C. Opposite implications for sibling dominance

After A's alternative drops `i` (good) and `j` (bad), identify residual
chains by a capacity-preserving bijection. For every A goal in bad require
a subset A goal in good; for every B goal in good require a subset B goal
in bad. This compares the original colors, not current side-to-move.
Simulate A's bad strategy in good, transporting B choices back. Until a
terminal event the same drops are legal. A wins no later in good on any
bad winning path; B cannot win earlier. If bad ends in B's win first,
any further play in good is at least as valuable to A. Full draws cannot
become losses. Hence `value(i) >= value(j)` including distance. Equality
is allowed; removing j is not a claim that it is suboptimal. For two
last-cell columns use the transposition of the two tips. Never remove
both representatives of a tie.

**Native sufficient condition.** Every live line through j of either color
must also contain i. If A's bad win uses j, A has also taken i, so after
transport it still has both. A B win in good cannot use j because A has i.
Other wins transfer directly (a bad A win using i but not j is also
preserved: i was taken immediately in good). Apply to surviving legal
ceiling moves only, after existing tactical tests. Transitivity preserves a
maximum even if a representative is itself later removed. There is no
alteration of `get_best_move` or claim to enumerate all ties in search.

## D. Conditional brackets, without a height table

B always follows directly above A if possible; after a ceiling drop choose
any legal fallback. Suppose A wins first on L. Two consecutive **future**
vertical cells are impossible, even on the last attack. For a nonvertical L:

* Every initially empty support immediately under a new A member must
  become B, else B would have replied in L. Already occupied supports
  retain their real colors. This includes the usual translated shadow.
* For each possible last new member q, every other new member below
  ceiling forced a B reply above it before q. If these replies, mandatory
  supports and old B contain **any** four for each q, A could not win
  first. Never include the reply to q.

Reject the policy if even one target survives. Otherwise `V <= 0`, for
arbitrary width, height, parity and legal fallback order. This is one policy
with necessary conditions on its losing paths, not independently selected
policies per line. No inference about B winning or about the date.

## E. Cutsets and last-drop exceptions

Use exactly the [top pairs](../pairing/README.md) or [single capped board](../pairing/cap.md).
Reserve each vertical upper for B, match remaining playable singletons
disjointly. Let R be those uppers plus old B. In the odd case remove d
cells strictly above a nonplayable B completion that becomes a reserved
upper. Play cannot enter that suffix: B wins at the cap if reached.
Keep the lower mate in the attack set and allow it as the last drop.

Reject if A could align vertically outside R. For a remaining nonvertical
target L, every R cell **strictly below a new target** must already be B
on completion by gravity, regardless of the direction of the B line.
Every new target other than the last with an R square immediately above
also forced that reply (a playable singleton has no reserved upper directly
above). Combine these cells with all old B. As in D, require a prior B four
for **every** candidate last cell. A translated guaranteed line strictly
below L is a cheap special case, including under old members by gravity.
The bit subtraction `holes - bottoms_of_touched_columns` forms all strict
predecessors; nonvertical lines have at most one bit per digit. Thus a
successful test excludes A winning. It need not exclude a draw.

## F. Simultaneous line debt

When E succeeds, consider all fours within R. If none exist return zero.
Otherwise B must win by exhaustion of the active pairs at latest. Just
before the last A,B round every such four still lacks at least one
initially empty member. A disjoint packing of their **missing sets**
therefore needs at least k different still-unopened pairs, where k is
the packing size. Shared old stones are free. Greedy packing is enough;
counting overlapping obligations separately would not be sound. The final
round consumes one pair, leaving at least `2(k-1)+d` holes, where d is
zero or the excluded suffix length. Hence `V <= -(k + floor(d/2))`.

On uncapped boards, if every missing member of one promised line is at
least r pairs deep counting from the top, one unfilled member demands
at least r unopened pairs in its column. Take the **max**, not the sum,
of this and the packing bound. This is an upper bound, not exact. The lab
uses D and E only for nonnegative alpha, F only for negative alpha,
returning a proof only when it fails low, after forced propagation. Existing
null-window negation, TT entry types, stop propagation and move checks stay
in place. No proofs or partial results are separately cached.

## G. Pumping the ceiling of a dynamic policy

Use zero-based rows. Set `H=K+5`. Start with all stones below K. On a
finite board of height H ignore wins through row H-1 by either color.
Seek a nonloss policy for B. Against A at row `K..H-2` B **must** play
immediately above, except to win immediately on a counted line. At all
other attacks B is free. The policy may depend on the whole colored
position and attack. `lift.cpp` is the AND over attacks of OR over those
legal replies, checking the A win first. Its memo key consists of the
height headers plus all A bits below them; B occupies the complement
below the headers. Only A-to-move states are queried.

**Extension lemma.** Success suffices for nonloss at H and at height
`H+2d` for any d >= 0. In fact the even increments may differ by column.
In actual play any A line reaching row H-1 or above has minimum row
at least K+1. A vertical would require consecutive new A drops. For a
nonvertical, each supporting square is in the mandatory follow region.
If A owned such a support B would already have answered on the target
or won. Thus all four supports belong to B, giving an earlier B four.

Simulate the short board exactly below its last row. When a column has
one virtual cell left, it has an **odd** positive number left in reality.
If A enters it with at least three left, answer above and change no
virtual state. At one left, pass the real top attack to the virtual policy.
If B enters the virtual last cell voluntarily, play in that real column;
an **even** number remain above it. In virtually full columns answer every
real A move above, in pairs. In particular a compulsory reply to row H-2
is at the correct real height. Thus every reported top attack really is
at ceiling, all skips are legal pairs, and a counted B win transfers.
If virtual play fills the board, only high cells remain. Even if B is
to move, follow whenever possible and otherwise play anywhere legal.
The support argument still excludes an A win. At a low A win no virtual
skip can have changed that low region. This proves a one-sided bound,
not preservation of exact distances or validity of arbitrary height lifts.

### Consequences of the checked streams

**For every H >= 4, empty 4xH, every one-drop opening x, and every
two-drop prefix xx are draws.** For H=4,5,6 the streams check the actual
finite board without restrictions. Use H=7 with K=2 for all larger odd
heights, H=8 with K=3 for larger even heights including 8. The `empty`
stream gives the second player nonloss. Its initial response to each x is
x. The `0` and `1` streams put the *first* player in the role of B after
opening in the indicated column. Reflect on the base board for `3` and
`2`. These give first-player nonloss against **every** second move. Both
strategies are available at xx, and the corresponding nonloss bounds also
meet at x and at the root. By G even the four column ceilings can be
extended independently from the 7 or 8 base by even amounts; reflect the
base policy before extending, not the unequal final heights.

**On 5xH at odd H >= 7, opening 0, 1, 3 or 4 guarantees first-player
nonloss.** Apply the 5x7 `0` or `1` strategy or its reflection. This gives
no upper bound, and does not settle the center opening. The 5x6 empty
stream proves the other direction on even heights >=6, not the same game.

`certificates/*.txt` contains one digit per B response in depth-first
order. `verify.py` reconstructs the strategy from scratch, trying legal A
columns in ascending order, stopping before any reply on a full board.
Consume one digit per attack with room to respond. Require legal B and a
same-column reply in the forced band unless B wins below the virtual top.
Recurse until a counted win or exhaustion, expanding each exact colored
A-turn position once (reuse its policy on subsequent visits). Check every
A win including the top and reject surplus or missing choices. No native
hash, pruning, or generator search outcomes are trusted. See
[policy sizes and root replies](policies.jsonl). An empty prefix denotes
the empty board, not a pass. `lift.csv` separately counts synthesis states
including failed alternatives; a zero there is not a proof of a game loss.

## Five-column continuation

[Series 2](frontier.md) settles the center nonloss left open by G,
proves finite 5x7 draws (empty, x and xx), and proves draws from
empty and x when either parity of columns is independently extended
by even amounts. The two sets of extensions cannot be inferred to
compose. See [reproduction](reproduction.md#five-column-frontier-certificates).

[Series 3](visible.md) instead exposes the first pair. The compressed
state needs no color on spent tokens; a seal can replace a whole
subtree by unconditional follow. Together the L and M base strategies,
earlier opposite bounds and small finite witnesses prove the empty
draw on **every 5xH, H >= 4**. See the [case table](visible.md#closing-the-small-bases)
and [proof replay](reproduction.md#all-height-five-column-theorem).
