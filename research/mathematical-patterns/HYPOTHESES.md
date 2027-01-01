# Hypothesis ledger

Status vocabulary: untested, in progress, blocked, disproven, proved, measured.

All use mover-relative colors and remaining capacity. See [proofs](proofs.md).

* A **proved, measured**. Repeated goals with nested holes permit absorption
  and chain renaming. Reduces full-family keys; quadratic inclusion checks
  and factorial worst-case permutations limit larger boards. Must preserve
  cell depth; unions lose conjunctions. No counterexample to the full rule.
* B **proved, measured; score shortcut disproven**. Unused columns occur
  in different partitions. One counter removes branching; scan live union
  once. Parity gives WDL and a sharp score interval, not an exact score.
  Arbitrary widths; including a covered active cell breaks the simulation.
* C **proved, measured; one-way shortcuts disproven**. Ceiling siblings often
  differ in one goal only. Two opposite implication tests preserve value,
  not uniqueness. Quadratic in family size per bijection. Test a cheap
  sufficient condition before recursion. See COUNTEREXAMPLES for minima.
* D **proved, measured**. Conditional brackets: in follow-up play each future attacker stone
  promises a lower support and, unless last or at ceiling, an upper reply.
  These can force earlier defender fours even at odd hole counts. Testing
  all last cells avoids charging a late reply. No height table, any width.
* E **proved, measured**. Cutset races: a guaranteed responder line need only
  have its missing cells forced below the attack or by earlier replies,
  not match direction or column window. A single surviving attack defeats
  the proof. Like D, linear in segments with at most four last-cell tests.
* F **proved, measured**. Several promised lines impose simultaneous tail
  debts. Pack disjoint missing sets, not necessarily disjoint columns.
  Linear greedy scan; overlap can make it weak, especially on wide boards.
  D-F have no known counterexample under the stated hypotheses (dense.csv).
* G **proved and replayed**. Above a fixed band,
  paired attacks are invisible except when a column reaches ceiling.
  Replace fixed-priority policies by a colored AND/OR game with free
  replies below the band. Memo size can grow exponentially with width/K.
  A low attack near the ceiling could break lifting: require four rows
  of separation and never rely on a virtual top win.
* **Open**: empty 5xH always draws. K=2 and 4 do not supply the odd
  upper bound, nor does K=3 give an even lower bound. A failed synthesis
  result only excludes that restricted response class.
* H **proved, measured**. G forces three rows of replies solely because of
  crossing diagonals. Keep the last low row forced and test the actual
  crossing obligations at their activation instead. Sufficient for the
  missing center lower bound but not the empty upper. See [frontier](frontier.md).
* I **measured, negative**. A single choice of B token changes the
  parity of subsequent high A cells. Guard only attacks consistent with
  this necessary condition, allowing free low replies. Still insufficient.
  Even the causal retry declines. **Proved separately**: on the finite
  5x7, B can defend without ever needing a top-row win. The difference
  between actual and virtual token ownership matters; see [frontier](frontier.md).
* J **proved and replayed**. Nonadjacent tall columns leave only isolated
  diagonal endpoints above the short ceiling. A high attack makes its
  B support certain even when an unconditional B claim would be unsafe.
  Both column parity classes separately admit draws from 5x7; combining
  them introduces new diagonals. See [theorem J](frontier.md).
* K **blocked**. With all columns extensible, pins repair the row-7
  obligations but not row 8. Omitting the final high attacks on actual
  5x9 passes; literal minimax over all compatible last-turn suffixes
  does not. Keep more information *before* the final virtual turn.
* L **proved and replayed**. Promote the first hidden pair to the
  colored position. An immediate follow above attacks in rows 6 and
  7 plus the row-8 frontier test now suffices. Empty and all openings
  on odd 5xH, H >= 7, draw. [Proof and witnesses](visible.md).
* M **proved and replayed**. At even height eight, relaxing only
  row 5 relative to L8 permits an edge-opening nonloss. Together with
  G this proves draws from empty, `0`, `4`, `00`, `44` on every even
  height >= 8. The center test declined; not proof of loss.
