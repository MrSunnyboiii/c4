# Handoff: mathematical patterns

Baseline `8615ccc331929fdfd5af3f50a97daed7df37d87c` (remote master);
branch `research/mathematical-patterns`. Objective: prove and measure novel
exact reductions, especially continuation equivalence; full mission and
restart protocol in [RESEARCH_PLAN](RESEARCH_PLAN.md).

Checkpoint 1: audit and pre-change profile complete, discovery in progress.
Original plan committed in `793f12c`. Read DISCOVERIES (prior art),
HYPOTHESES (A-F), BENCHMARKS (command and raw baseline), FAILED_APPROACHES
and COUNTEREXAMPLES before continuing. No new proof validated or counterexample
found yet. No changes to solver. Last validation: unmodified 4x8 probe
returned 0 cold/warm and verified move 1, 308231 cold negamax calls.

Next: reuse `research/pairing/oracle.py:Game` for full 4x4 falsification;
build the column quotient and new reply certificates independently. Keep
single-worker control: inherited plain shared TT writes and cancellation
flag are not race-free. Do not conflate TT exact scores with optimal moves.
