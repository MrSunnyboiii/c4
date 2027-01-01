# Discoveries

## Audit before experiments

Inspected master, optimizer instructions, native tests, bindings, research
reports, PRs 1-11 (open and merged), and the five other remote branch tips.
`src/solver/position.cpp` uses low-to-high columns with one sentinel per
column; mover-relative boards swap on every drop. Strong magnitude at
terminal ply t is `1 + floor((WH-t)/2)`. `solver.cpp` checks wins before
draw, then searches integer null windows. `search.cpp` propagates unique
safe moves and forced blocks (including sign changes), rejects exposed enemy
completions, tries reply bounds, then enhanced TT cutoffs; `negamax` counts
calls, not forced plies. `entry.h`/`table.cpp` use a partial key and adjacent
slots with an odd modulus. Do not truncate a variable-length description
into this field. Stored moves are checked by a child solve; `score_move`
also has cancellation generations and an optional immutable root book.

* `research/pairing`: top-aligned even-hole plans (also odd H), playable
  singleton pairs, same-direction precedence and one odd-suffix threat cap.
  Never delete the cap support (`000121122` on 4x4). Branch `singleton-lines`
  covers residual fours with ONE disjoint matching, not independent pairs.
* `research/four` already compared full colored hole families under reflection
  to production's dead-stone keys. It also proved odd-height 4-column draws
  with fixed cross/follow/fallback policies. `research/wide` projects those
  policies with an outside-hole counter; 5x4 `01323` breaks deletion.
  `five-column-draws` tests 3,120 policies per height, reports no 5x5 empty
  success in that class and separates even-height upper bounds from draws.
* `research/opening-book` optimizes repeated queries, not new internal nodes.
  `perf/bound-reuse` documents why an EXACT entry can carry a bad move.
  `storage-keys` rejected lazy keys, bypass and a separate tier; the
  `move-ordering-results-ae8c91b` forced-reply bonus increased held-out nodes.
  Book, root windows, ordering and TT identity stay out of the experiment.

Primary source consulted: Victor Allis, [A Knowledge-Based Approach of
Connect-Four](https://tromp.github.io/c4/connect4_thesis.pdf), 1988,
chs. 5-9 (Git blob `e1bba8b681d573bcd9677b3c8ddd7b299f7caab4`).
Claimeven/Vertical reserve a square or deny a conjunction, Baseinverse
crosses playable cells, and Aftereven/Before use precedence. Lowinverse,
Highinverse, Baseclaim and Specialbefore combine choices subject to resource
and zugzwang compatibility. Odd threats can change control. Rather than
assume arbitrary local rules compose, test whole policies and conditional
ownership. Claims of novelty here concern this repository, not priority
over the literature.

## First cycle: a smaller exact game

[Raw counts and witnesses](discovery.json). All 161,029 reachable 4x4 boards
including 26,740 terminals. On the 134,289 live boards, full hole families
under reflection yield 35,223 classes, absorption 31,378, then permutation
and the neutral bank 10,472. Checked all 304,574 legal move values after
transport, including 51,891 boards with tied optima. Among ordered pairs
of ceiling moves 86,634 pass both implications; 23,302 are strictly better.
These counts include immediate tactics, not available search savings.

An exact symbolic solver on the quotient needs no board after encoding.
Starting empty, 10,642 memo misses (including terminal codes, not directly
comparable to live classes; passes can retain nonminimal orientation).
The unpruned oracle has 161,029 distinct boards, but native alpha-beta
already skips most. Python permutation enumeration is not a proposed hot path.
In 41,644 different-bank comparisons against the first same-parity class
representative, 31,410 scores stayed equal. WDL never changed. This led to
the sharp interval proof, not a statistical pruning assumption.

## Dynamic high-band policy

Both distinct four-column openings passed the K=3 height-8 AND/OR test in
`lift.cpp` (lift.csv). Thus [G](proofs.md) supplies the missing lower bound
for even heights >= 8. The K=1 failures reflect the policy restriction,
not lost games. Independent coordinate replay also checked the missing
small and odd bases. All four-column openings draw at every H >= 4,
including a same-column answer. Four of five openings guarantee nonloss
on odd-height five-column boards H >= 7. No inference from a run of draws.

## Five-column continuation

[H](frontier.md) adds the missing center at every odd height >= 7,
and covers noncentral openings already at odd heights >= 5. A separate
finite 5x7 strategy handles all A lines without relying on any B win
through the top. Its same-column opening replies establish draws at
empty, x and xx when combined with H. J covers extensions within either
column parity separately. K failed to track which player actually took
the first cell above the low board.

## Visible first pairs

[L and M](visible.md) make the first high pair literal and discard
only the colors of later spent tokens. The key strategic change is
the inner response `12`, not `11`, on odd heights >= 9, and freeing
row 5 on the height-eight edge defense. A sufficient condition for
switching permanently to follow eliminates large witness subtrees.
Both bounds now meet at empty on **every** five-column board from
height four. Every odd opening draws. The [isolated evaluator](five.h)
intersects the two strategies to certify particular moves, not just
scores. See [measured effects](BENCHMARKS.md#series-3-proof-based-opening-queries).
