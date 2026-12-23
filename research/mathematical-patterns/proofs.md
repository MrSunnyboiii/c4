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
