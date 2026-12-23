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

Checkpoint 3 (`a9e0cf8` implementation, then dense validation):
`python3 research/mathematical-patterns/build.py lab 4x4` compiles the research-only
hooks, `probe.cpp` and `rules.h` (mask 1/2/4/8 for C/D/E/F). First smoke
tests exposed inverted race mask and reversed tip test (COUNTEREXAMPLES).
Both corrected and rebuilt. Proofs D-F in proofs.md. Last successful
validation: dense.csv, all applications on every reachable 4x4, 4x5,
5x4 and 5x5 board (69763700 on 5x5). Run `build.py dense 5x5` with Python
then `build/patterns/5x5-dense build/patterns/5x5.records`; completed
postorder records resume, use fresh paths after rule changes.
Checkpoint 4: `4c6d6e6` dense checks replayed byte for byte. Integrated lab
mask 15 matched oracle scores and optimal move membership across all 4x4,
mirrored 4x5/5x4/5x5 subtrees and sampled suffixes including 5x12 and 6x10.
See `checks.jsonl` for completed `check.py` slices. In this directory run
`python3 check.py checks.jsonl` then `python3 bench.py timing.jsonl` after
compiling required modes with build.py (bench.SHAPES, bench.REPLY).
Skip any completed rows. Checkpoint 5 (`f267051`): timing journal being
filled. First empty 4x10: master 5190103, pair 2955653, all 1266598,
with FOUR_REPLY and all 442448. Use all repetitions before timing claims.
Cycle G breakthrough: both 4x8 openings 0,1 pass the K=3 AND/OR restriction
(37548/68587 states), hence a first-player nonloss strategy for all even
heights >=8 by proofs.md. H=6 K=1 fails, H=10 K=5 passes as a cross-check.
See lift.csv. Generate with `g++ -std=c++20 -O3 -DBOARD_WIDTH=4 -DBOARD_HEIGHT=8 lift.cpp -o /tmp/lift` (use a private build path instead on shared machines)
and run with prefix `0` and `1`. Matrix complete (822 records, 49 timeout).
Next: independently verify finite policies, check small exceptions and
five-column extension, summarize timing and report. Keep
single-worker control: inherited plain shared TT writes and cancellation
flag are not race-free. Do not conflate TT exact scores with optimal moves.
