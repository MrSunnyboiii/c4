# Five columns: the empty draw is not an all-openings draw

**One strategy handles both overlapping windows at every even height.** It
proves that the *second* player cannot lose, not that the first can draw.
The exact searches supply the other half on the measured boards. At 5x4
an edge opening loses; at 5x8 it is an **inner** opening that loses. Simply
extrapolating the 5x5 and 5x6 opening values gives the wrong answer at 5x8.
At odd heights the same style of proof does establish an in-play result:
after `13` or `31` the first player can avoid losing for **every odd H ≥ 5**.
It does not cover the other replies to those openings. We did not prove an
empty draw at every height.

## What actually draws?

Columns are zero-based. The first number is the score for the **first**
player at the root. The other numbers are for the **second** player to move
after the indicated opening, not move values for the first player. Strong
win magnitude is `1 + floor((5H - terminal_ply)/2)`; negate a child to get
its parent's move value. At H=4–9 all five children were solved directly.

| H | Empty | 0 edge | 1 inner | 2 center | 3 inner | 4 edge | Drawing first moves |
|---:|---:|---:|---:|---:|---:|---:|---|
| 4 | 0 | +1 | 0 | 0 | 0 | +1 | 1, 2, 3 |
| 5 | 0 | 0 | 0 | 0 | 0 | 0 | all |
| 6 | 0 | 0 | 0 | 0 | 0 | 0 | all |
| 7 | 0 | 0 | 0 | 0 | 0 | 0 | all |
| 8 | 0 | 0 | +2 | 0 | +2 | 0 | 0, 2, 4 |
| 9 | 0 | 0 | 0 | 0 | 0 | 0 | all |
| 10 | 0 | 0 | +3 | 0 | +3 | 0 (mirror) | 0, 2, 4 |

Thus `V(empty) = max_c -V(child_c) = 0` in every row, but for different
reasons. All children being **nonnegative** proves second-player nonloss
against *every* opening. One child being **nonpositive** proves that the
first player has *some* nonlosing opening. For example, with optimal play
after a losing inner opening at height eight, the second player wins on
ply 38. Equal scores after reflection need not mean equal node counts.

[Raw 5x4 baseline](baseline-4.csv), [matched 5x5–8 runs](bench_timing.jsonl),
[5x8 edge confirmations](edges-8.csv), [5x9 children](openings-9.csv).
The README's empty draws through H=13 are prior finite results, not
training labels or an induction axiom. With one worker and the ordinary
pairing rules, a 30 s cold full-range empty search reproduced H=9
(38,282,823 recursive nodes); H=10–13 timed out. [Raw attempts](tall.csv).
At H=10 the **single** `[-1,0]` root window with a 32 MiB TT finished:
71,807,079 nodes, 21.49 s, fail-high at zero. Together with the even-height
upper bound below, this independently reproduces the exact draw. H=12
timed out at 90 s on that window; no lower bound follows from a timeout.
See [one-sided results](lower.csv). A separate [128 MiB full-range
run](openings-10.csv) solved the empty 5x10 in 32.72 s. Both edge children
missed its 45 s process budget; [column 0](edge-10.csv) finished in
48.05 s with the longer budget. Only column 4 at H=10 is supplied by
reflection. H=11–13 remain published draws, not newly reproduced here.

## Why the parity and the overlap matter

Use the middle adjacent pair `(1,2)`. It belongs to **both** `0..3` and
`1..4`. At even height, answer in the attacker's column except (a) the
first attack in either untouched paired column gets a reply in its mate,
and (b) if the attacked column is full, reply in the mate. The other
three columns always receive complete same-column turns and never overflow.
This specializes Victor Allis, [*A Knowledge-based Approach of Connect-Four*](https://tromp.github.io/c4/connect4_thesis.pdf)
(1988), §2.2 and §10.1. It is not a new all-heights draw theorem.

Here is a direct check, with rows numbered from **one**. In the ordinary
columns `0,3,4` the attacker gets only odd rows. In the special pair the
bottom row is split. Until one special column fills, both have odd height
at turn boundaries: an attack gets an even square, the same-column reply
gets the odd square above. When the attacker first reaches the even ceiling,
the mate is still odd and not full. Its next (even) square goes to the
responder; its remaining holes come in ordinary pairs. So on **each odd
row** at least one of the two special squares is the responder's, whenever
those squares have been filled. No attacker vertical run can reach four:
even in a special column there is at most a double at the base or parity
switch, separated from subsequent attacker stones by replies. An odd-row
horizontal needs both special columns; an even-row one needs an ordinary
column. A diagonal in `0..3` uses ordinary columns 0 and 3, at opposite
row parities; in `1..4` it uses ordinary columns 3 and 4, again opposite.
Each requires an impossible even-row attacker stone. These ownership
constraints hold in fictitious play to exhaustion. An earlier attacker
four could not be undone by a later reply. This proves `V(first) <= 0` for
**all even H >= 4**, without treating either window as a separate game.

At odd H an ordinary column **can** fill on an attack. Sending the overflow
to the lowest-numbered available column changes who gets its next squares;
the parity invariant above is gone. Sections 5.1–5.3, 6.1–6.3 and 7 of
Allis distinguish a same-column claim from a cross-column denial: in
diagram 5.3 the same attack on b1 requires either a1 or b2. A list of
individually defensible segments is not a legal simultaneous strategy.
The existing [reply-pair](../pairing/README.md) proof instead matches all
odd-column singletons on an **even-hole** board. Its [capped variant](../pairing/cap.md)
can use a preexisting defender winning square to truncate one column on
odd-hole boards; an empty board has no such square.

See the [policy experiments and two-row argument](policy.md) for the
five-height-tuple checker, finite discovery and frozen holdout, histories
where reply prescriptions conflict, and what can actually be lifted. A
failure here is not a minimax win. Conversely, an actual loss against
one named policy refutes *that policy*, not the empty-draw conjecture.

In particular, pairing the two **outermost** columns `(0,4)` instead of
`(1,2)` fails regardless of fallback order: `04 11 22 3` wins on the
bottom of `0..3` before a column ever fills. Reserving the center for the
last fallback is powerless here. With no cross at all, `00 11 22 3` wins
for the same reason. Both witnesses apply to **every H ≥ 4**. At 5x5 all
3,120 policies in the wider discovery family have legal losing histories
from empty, not merely a missing certificate.

We also tested a different way to keep the odd-height **lower** proof
legal. After an opening, reserve its column for follow-up and partition
the remaining four columns into two pairs. All three components now have
even remaining area. Each pair can independently cross on its first turn
or skip the cross; if the attacked column fills, it spills **only** to
its mate. Try all 3 partitions × 4 cross choices × 3 inequivalent
openings. **All 36 policies lose at 5x5 and all 36 lose at 5x7.**
The [script](blocks.py) computes final colorings from the small components
but checks first wins on the *whole board*. [5x5](blocks-5.csv) and
[5x7](blocks-7.csv) record a legal attack suffix for every case; prepend
the indicated first-player opening. Local even parity solves legality,
not the conflict between diagonals in the two windows.

## Independent checks

[mini.cpp](mini.cpp) knows no production headers, pruning, reflection, or
TT bounds. It enumerates every legal drop, checking the previous mover's
coordinate-enumerated segments through the last drop **before** a full
draw. The cache indexes exact two-color column strings: at height `k`
the digit `2^k-1 + first_color_bits` ranges from `2^k-1` to `2^(k+1)-2`,
disjoint from every other height. The last move need not enter the key:
on a reachable board all new wins pass through it and play stops there.
Independent whole-game minimax reproduced the first two heatmaps:
**3,945,711** reachable positions on [5x4](mini.csv) and **69,763,700**
on [5x5](mini-5.csv), including terminals; the files give counts by ply.
The dense 5x5 array takes 992,436,543 bytes. No whole-game enumeration
is claimed above 5x5.

For an independently generated eleven-hole root **and its reflection**
at each larger discovery/holdout height, [check.py](check.py) used
`pairing/oracle.py::Game.exact` (both row-major occupancies, coordinate
segments, all legal children). At **every** descendant it checked both
compiled scores, terminal no-moves, and membership of each live returned
move in the independently optimal set. Results below include terminals;
the `tied` and `different` columns count live positions. All completed
within 180 s per height. [Prefixes, builds and raw counts](checks.jsonl).

| H | Positions | Loss / draw / win | Tied | Different optimal choices |
|---:|---:|---:|---:|---:|
| 5 | 2,462 | 758 / 1,044 / 660 | 450 | 22 |
| 6 | 1,798 | 674 / 472 / 652 | 216 | 4 |
| 7 | 652 | 156 / 360 / 136 | 64 | 8 |
| 8 | 316 | 178 / 0 / 138 | 52 | 0 |

## Does a nonloss proof pay for itself?

[Matched benchmark, policy, actual windows, memory and reproduction](bench.md).
The one opt-in experiment generalizes the existing local reply lookup,
not minimax and not an opening book. On six expensive 5x6 in-play roots,
135,133 post-pairing visits in the baseline tree satisfied it, only 66,558
had a window it could cut, and **16,494** cuts actually occurred after
pruning changed the tree. Nodes fell from 235,323 to 143,287; cold time
including initialization went from 48.66 to 45.69 ms. On the six expensive
5x5 roots nodes also fell, but cold time **rose** from 8.21 to 9.92 ms.
Cheap held-out in-play roots fared worse. These are sums of per-root
medians on a shared host, not a universal speed ratio.

**Recommendation:** keep the lookup opt-in; its strongest case is a large
search or an already initialized table, not a fresh process for a cheap
position. For a general theorem, the missing piece is a first-player
nonloss strategy and an odd-height defense that controls cross-column
overflow, not more evidence that a root returns zero.

## Reproduce the independent and taller-board runs

From the repository root, GNU/Linux, GCC 13 and Python 3.12. [Policy
experiments](policy.md) and [matched benchmarks](bench.md) have separate
commands. The PDF is not vendored: the copy published by `tromp.github.io`
has SHA-256 `bca0a6bf53262e214dbff21ea4f878a1ba5298d15a11d93ce7eda3a1a326be86`.

```sh
mkdir -p out/five
for h in 4 5; do
  g++ -O3 -Wall -Wextra -std=c++20 -DMINI_HEIGHT=$h research/five/mini.cpp -o out/five/mini-$h
  (ulimit -v 1400000; timeout 130 out/five/mini-$h)
done
sh research/wide/build.sh 5 4 base
python research/five/openings.py 4 out/wide/5-4-base 30
for h in 5 6 7 8; do  # after building base/on as in bench.md
  timeout 180 python research/five/check.py "$h" out/five/bench/$h-base out/five/bench/$h-on || exit
done
for h in 5 7; do timeout 120 python research/five/blocks.py "$h" || exit; done
python research/five/openings.py 8 out/five/bench/8-base 180 0 4
for h in 9 10 11 12 13; do sh research/five/build-tall.sh "$h" || exit; done
python research/five/tall.py
python research/five/openings.py 9 out/wide/5-9-base 55 0 1 2 3 4
sh research/five/build-tall.sh 10 large
python research/five/openings.py 10 out/five/large-10 45
python research/five/openings.py 10 out/five/large-10 150 0
for h in 10 12; do
  sh research/five/build-tall.sh "$h" lower || exit
  timeout 90 out/five/lower-$h || { rc=$?; test "$rc" = 124 || exit "$rc"; echo "$h timeout"; }
done
```
