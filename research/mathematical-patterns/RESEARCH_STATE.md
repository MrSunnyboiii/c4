# Handoff: mathematical patterns

Baseline `8615ccc331929fdfd5af3f50a97daed7df37d87c` (remote master);
branch `research/mathematical-patterns`. Objective: prove and measure novel
exact reductions, especially continuation equivalence; full mission and
restart protocol in [RESEARCH_PLAN](RESEARCH_PLAN.md).

Checkpoint 2: audit/profile (`2295e46`) and quotient cycle complete.
Original plan committed in `793f12c`. Read DISCOVERIES (prior art),
HYPOTHESES (A-F), BENCHMARKS (command and raw baseline), FAILED_APPROACHES
and COUNTEREXAMPLES before continuing. [Proofs A-C](proofs.md) include the
neutral-pair WDL and sharp score interval theorem. One-sided dominance and
parity-as-score refuted; fixtures in discovery.json. No solver changes.
Last validation: 161029 reachable 4x4 states, full legal move vectors and
symbolic minimax agree. 10472 live classes vs 35223 before reduction.
`mkdir -p build/patterns; python3 research/mathematical-patterns/discover.py build/patterns/discovery.db`
resumes 4096-state SQLite batches (use a fresh database after logic changes).

In progress after `2f25e68`: `build.py lab 4x4` compiles the research-only
hooks, `probe.cpp` and `rules.h` (mask 1/2/4/8 for C/D/E/F). First smoke
tests exposed inverted race mask and reversed tip test (COUNTEREXAMPLES).
Both corrected; rebuild all binaries before use.
Next: independently validate the corrected D-F and cheap C. Keep
single-worker control: inherited plain shared TT writes and cancellation
flag are not race-free. Do not conflate TT exact scores with optimal moves.
