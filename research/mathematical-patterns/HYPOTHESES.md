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
* D **untested**. Conditional brackets: in follow-up play each future attacker stone
  promises a lower support and, unless last or at ceiling, an upper reply.
  Can these force unrelated earlier defender fours even at odd hole counts?
* E **untested**. Cutset races: a guaranteed responder line need only have its *missing*
  cells forced below the attack, not match direction or column window.
* F **untested**. Several promised responder lines impose simultaneous tail debts. Can
  we strengthen the deadline by charging independent unfilled columns?
