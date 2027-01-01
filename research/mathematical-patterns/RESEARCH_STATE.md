# Handoff: mathematical patterns

Series 1 baseline `8615ccc331929fdfd5af3f50a97daed7df37d87c`;
original branch `research/mathematical-patterns`. Objective: prove and measure novel
exact reductions, especially continuation equivalence; full mission and
restart protocol in [RESEARCH_PLAN](RESEARCH_PLAN.md).

**Current phase: series 3 complete, visible first pairs.** Branch
`research/visible-frontier` from master
`fa1002a93e284a734c3cbfe6a0ffa2905eb88c8a` (merged #14, identical
tree to `843ab82`). The three series-2 replay commands below matched
the published counts. Do not regenerate any of the 21 ray experiments.
L replaced the virtual row-6 token by two literal cells plus a row-8
token. It records the real first pair in the ordinary colored board,
requires follow at 6,7 except for immediate counted defender wins,
and uses H's crossing guard at 8. L passed at `22` (16181957 visits).
`python3 visible.py 22` verified 196953 digits and 384670 attacks.
Together with H, the center opening and `22` now draw on every odd
5xH from H=7. `00` independently passed (626301 attacks), `11`
declined. `12` passed (590134 attacks independently checked) and `10`
declined. **Odd ladder closed**: empty and every x draw on every odd
5xH from H=7. Use existing same-column defense for H=7 and L answers
`02224` for H>=9. All three L witnesses passed on 1601105 attacks;
commands and proof in visible.md. L8 declined `2` and `0` (536580 and
6041948 visits). M8 declined `2` but **proved** `0`: replayed 1961305
attacks and 1068029 replies. G's even upper also matched its recorded
19331 replies. Thus empty 5xH draws for every H >=7, opening at an
edge always suffices. Generated finite witnesses for missing 5x4 bounds,
5x5 upper and center, and 5x6 lower (not new finite scores).
`python3 visible.py finite` matched 824249 replies. **Theorem:
empty 5xH draws for every H >=4; every opening draws at every odd
height >=5; an edge draws for every height >=5.** Use center at 4.
L10 and M10 declined center `2` in 110748204 and 266791748 visits.
Do not infer a loss. `five.h` is implemented only for the opt-in native
research probe. `python3 openings.py` checked 2080 dispatch cases and
50 native positions including children through height eight. Timings
complete (`visible/timing.jsonl`, 71 processes, 5 timeouts). Empty 5x9
pair 33419407 nodes / 6265.62 ms to zero calls. 5x8 `1` correctly misses
and returns +2 via master. The four-way synthesis ablation is complete
(`visible/ablation.jsonl`, 36 records). Seal plus token-color pooling
reduced cache misses 23.2% and summed median process time 13.2% on
three interior proof roots. Last checks: 3562410 L/M attacks and
2708264 new explicit replies including small bases; all recorded counts
match after extracting root replies, dispatch and native children agree,
both timing journals resume without appending, UBSan smoke on `00220334`.
See [one proof-check sequence](reproduction.md#all-height-five-column-theorem)
and [measurements](BENCHMARKS.md#series-3-proof-based-opening-queries).
No production or normal build changes.

**Resume at [NEXT_STEPS](NEXT_STEPS.md) item 1.** The next mathematical
question is the even inner opening. Only a strict win certificate
for the second player could prove that opening loses. No inference
from the finite +2 and +3 scores, and no strong distance from WDL.
Do not repeat the completed synthesis rows or timing journals. Before
resuming check branch, recent log, merge status and upstream master.
[Series 3 plan and checkpoints](visible.md).

## Historical checkpoints (superseded by series 3 above)

**Series 2, five-column frontier synthesis.** Branch
`research/ceiling-frontiers` from merged master
`422ffbe1d3ebf265b78344b63891d0e6a985f63f` (same tree as `4cec329`).
The original branch and baseline above refer to series 1. Replayed
verify.py, report.py and falsify.py against the published artifacts; all
match. No need to repeat the restricted 5x7/9 failures. H declined 5x7
empty and 5x6 center/edge (frontier.csv). H synthesis passed 5x5 after
0,1 and 5x7 after 2. `python3 frontier.py` independently verified all
1,013,464 replies. Thus the center too guarantees first-player nonloss
for all odd heights >=7. I (frontier/rays.cpp) declined 5x7 empty after
119182271 visits and 5x6 center/edge.

**5x7 checkpoint, resumed from `c9b275c`**: the free-last-low-row
parity-aware run was already complete and pushed, not interrupted.
Do not repeat it. The next untested control `I-low` passed the empty
root after 304929091 visits / 793868504 probes. With virtual tokens still
playable, low lines alone do not refute B; high guards are essential to
the rejection. This is **not** an upper bound for Connect Four.

**Parity retry after `01df642`**: `I-causal` restores all high goals
but allows B to pin a newly supported vertical before treating it as
a loss. The empty 5x7 still declined (185814104 visits / 389891829
probes). No proof of loss, or second-player nonloss from I-causal.

**Finite control after `e972a5a`**: I-finite-attack passed (312271193
visits / 767030558 probes). A wins anywhere on the real 5x7, B only
below row 6. `python3 frontier.py --finite-attack` independently replayed
2935127 replies at 1113449 A-turn positions (frontier/finite.jsonl).
Root replies are all same-column. With G/H this proves **finite 5x7
draws at empty, every x and every xx**. This certificate alone does not
prove a bound for H >= 9. Preserve the witness; no need to repeat synthesis.

**Isolation after `34b70ef`**: the I-saturate diagnostic passes (411686317
visits / 897591643 probes). Even charging A all unpinned ready row-6
cells together is insufficient for rejection. `I-rise1` adds just the
four diagonals topping out at row 7 and **declines** (227953542 visits /
481979666 probes). J-024 (extension only of 0,2,4; two surviving row-7
diagonals) declined in 84118406 visits. **J-race-024 and J-race-13 pass**
after crediting the conditional earlier B win on the endpoint support.
**J proved**: independently replayed 5290133 replies at 1962974
augmented states with 10562 conditional race checks (spaced.jsonl).
Starting at 5x7, independently add any even numbers of cells to columns
0,2,4 OR to 1,3, leaving the opposite parity short. Empty and every x
draw; for 024 the verified second moves in opening order are 0,2,2,2,4;
for 13 they are 0,1,2,3,4. Cannot superpose the policies.
**K-rise1 passes**: including pins among certain B stones repairs the
four-diagonal obstruction even with all columns extensible (298990949
visits / 560029846 probes). The full `K-rise3` declines (92127223 visits /
169500989 probes). `K-rise2` also declines (92489707 visits / 170325638
probes); K-rise1 is only a diagnostic. Even the 5x9-only ceiling test
K-two-extra declines (93407357 visits / 172242671 probes). **K-no-tail
passes** (159686848 visits / 299392149 probes): do not use as proof!
`K-exact-tail` (`dc6c74f`) instead requires nonloss on every compatible
physical suffix on a last-turn guard rejection, but still declines
(91838077 visits / 168982652 probes). The literal `defend` subroutine
matched coordinate minimax in both roles on 202 sampled 5x9 positions
with up to 11 holes (UBSan). **Then planned**: track the first hidden AB pair
per column before a B token. Split the first high attack into a visible
pair transition and a ceiling attack only when legal. B moving at T
without that prior pair owns T even if the token was not an immediate
pin. Include that history in memo and witness keys. Do not redo any of
the 21 rows in frontier/rays.csv. [Proofs and controls](frontier.md).

Research drivers only;
no solver defaults, production files or API changes. Read all notes here,
then check `git status -sb`, `git log -12 --oneline` and remote master.
Use [reproduction.md](reproduction.md) for full commands, flags and
checkpoint formats. To check the new proofs without resynthesis:

```sh
python3 frontier.py | diff -u frontier/policies.jsonl -
python3 frontier.py --finite-attack | diff -u frontier/finite.jsonl -
for s in 024 13; do python3 frontier.py --spaced "$s"; done | diff -u frontier/spaced.jsonl -
```

The five-column odd lower bound now meets the L upper bound.
The G/H/I failures are restricted policy failures. Do not spend time
regenerating earlier exhaustive games unless replicating or changing rules.
Use fresh scratch paths and keep the published data.

## Checkpoints

Audit/profile (`2295e46`) and quotient cycle (`2f25e68`) complete.
Original plan committed in `793f12c`. Read DISCOVERIES (prior art),
HYPOTHESES (A-G), BENCHMARKS (command and raw baseline), FAILED_APPROACHES
and COUNTEREXAMPLES before continuing. [Proofs A-C](proofs.md) include the
neutral-pair WDL and sharp score interval theorem. One-sided dominance and
parity-as-score refuted; fixtures in discovery.json. No solver changes.
Validation: 161029 reachable 4x4 states, full legal move vectors and
symbolic minimax agree. 10472 live classes vs 35223 before reduction.
`mkdir -p build/patterns; python3 research/mathematical-patterns/discover.py build/patterns/discovery.db`
resumes 4096-state SQLite batches (use a fresh database after logic changes).

Checkpoint 3 (`a9e0cf8` implementation, then dense validation):
`python3 research/mathematical-patterns/build.py lab 4x4` compiles the research-only
hooks, `probe.cpp` and `rules.h` (mask 1/2/4/8 for C/D/E/F). First smoke
tests exposed inverted race mask and reversed tip test (COUNTEREXAMPLES).
Both corrected and rebuilt. Proofs D-F in proofs.md. Successful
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
Skip any completed rows. Checkpoint 5 (`f267051`, `d92feeb`): timing
journal complete. Empty 4x10: master 5190103, pair 2955653, all 1266598,
with FOUR_REPLY and all 442448. Use all repetitions before timing claims.

Cycle G breakthrough: both 4x8 openings 0,1 pass the K=3 AND/OR restriction
(37548/68587 states), hence a first-player nonloss strategy for all even
heights >=8 by proofs.md. H=6 K=1 fails, H=10 K=5 passes as a cross-check.
See lift.csv. Generate with `g++ -std=c++20 -O3 -DBOARD_WIDTH=4 -DBOARD_HEIGHT=8 lift.cpp -o ../../build/patterns/lift4x8`
and run with prefix `0` and `1`. Matrix complete (822 records, 49 timeout).
4x4/6 native openings all draw. 5x7 K=2 prefixes 0 and 1 pass, supplying
first-player nonloss for odd heights >=7; empty test fails, so no draw
claim yet. 5x6 and 5x8 empty pass, all openings fail this test.
5x9 empty also declines after 25040898 states (not a loss). Witness extraction
and independent coordinate replay passed the 4x4,6,8 and 5x6,7 bases.

Checkpoint 6 (`154e0b7`): `python3 verify.py` replayed all 18 streams in policies.jsonl.
4x7 K=2 also passes all distinct roots. Theorem G in proofs.md covers
empty, x and xx on **all** 4xH, H>=4. `python3 verify.py --opening 1000000 3`
returned 0 and move 3 using H=8. All 18 regenerated byte for byte; the
verifier rejected truncated, surplus and illegal response data.

Checkpoint 7 (`ec77ac6`, `cbe65e4`): original and 8s extension runs complete,
all 37 distinct recommendations verified on fresh master children,
native 7x6 light suite passed. `python3 report.py > summary.csv` separates
timing.jsonl and extension.jsonl. BENCHMARKS.md: 4x10 both 442448 nodes /
111.17 ms vs reply 745965 / 144.24 and master 5190103 / 885.35. Mixed
held-out times despite 71418 -> 45219 nodes. `python3 falsify.py` minimized
late-reply and overlapping-debt errors to `00010` and `131101`. Corrected
code declines the first and returns -1 on the latter.

## Last successful validation and concerns

All published strategy streams independently replayed. Full applications
checked on 75,576,695 boards, integrated score/move checks on 546,787 lab
cases plus reply and UBSan slices. Cancellation smoke using `build.py cancel`
resumed empty 4x10 to 0 and 7x6 `640210` to +2. Single-worker only:
inherited shared TT writes and cancellation flag are not established
race-free. No Emscripten measurements. TT exact scores do not certify
stored moves. The finite verifier depends on Python assertions (rejects
`-O`). The discovery database and dense logs are local resumable scratch,
not authoritative proof files. Use the compact committed artifacts across
sessions. See [README](README.md) for conclusions and production advice.
