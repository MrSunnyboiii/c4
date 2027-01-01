# Series 2: lifting five-column strategies

For the subsequent resolution of the rectangular empty-board question
see [series 3](visible.md). The historical failed controls below are
retained to distinguish those restrictions from real game outcomes.

## H. Test a dangerous frontier, not a blanket reply requirement

Starting point: [G](proofs.md#g-pumping-the-ceiling-of-a-dynamic-policy).
Rows are zero-based, T = H-1. The same one virtual top token per column
simulates an arbitrary odd positive number of real cells above the low
board (rows 0 through T-1). Keep compulsory follow only on an A attack
at T-1, unless B wins below T. Ignore A,B pairs high in the column as
in G. In the low board the new strategy can now make real choices on
three previously restricted rows. The risk is a diagonal straddling T.

An A four entirely at or above T has four B supports if nonvertical,
and a vertical crossing T is impossible. For each diagonal crossing T
test a necessary condition for a first A win: its low members belong
to A, **all** high columns are filled through T-1, and the unique member
at T has B immediately below. Conditional on completion all higher
supports must belong to B too. If the union of these supports and old B
already contains a four, the attack cannot win first. Otherwise keep
the attack as a possible loss, even if the high colors might not realize it.
Check danger before an A turn (including invisible pairs) and when A
adds the last low member, **before** any B reply. On the latter move
the high cells may already be A. Test B low wins before handing back the
turn. This is an overapproximation of attacks, not extra defender choices.

**Negative**: [first trials](frontier.csv) (GCC 13.3 `-O3 -Wall -Wextra
-std=c++20 -DFRONTIER -DBOARD_WIDTH=5 -DBOARD_HEIGHT=7 lift.cpp`, pass
`-`; repeat with H=6 and histories `2`, `0`). The 5x7 empty upper test
declined after 13,443,823 states. Both 5x6 opening lower tests declined.
This concerns only the abstraction. The test assumes every higher
support is B without asking how its column got there.

**Positive**: 5x7 after `2` passes. Thus on every odd height >=7 **every
opening guarantees first-player nonloss**, including the previously missing
center. H also proves nonloss after `0`, `1` (or their mirrors) at all odd
heights >=5, even with independent even extensions of each column.
The 5x5 center test declines. Neither direction of extrapolation from a
failed test is valid. [Independent counts](frontier/policies.jsonl).

**Proof details.** The low board and virtual-token simulation have exactly
the correspondence of G. When A takes T-1 and B answers in the token,
the real answer is at T (no earlier high cell in this column). Any A
stone at T or higher has a B support, since an attack at its support
would have been followed or lost immediately. This deals with verticals
and wholly high fours. A crossing diagonal has one element at T and
highest row at most T+2. Suppose A completes it first. If the completing
move was low, test that actual A drop. If high, test the preceding
virtual A-turn state: any skipped high pairs left its low colors unchanged.
If play has outlasted the virtual board, all low cells had already been
fixed at the last turn with a token left (a last virtual drop must be a
token). If B consumes that last token instead, the resulting full A-turn
state is also tested unless B won low. Thus in each case the guard has
all low targets A, the high columns filled through T-1, and B below
the T member. All the hypothesized supports had to be B **before**
completion. A low B win was checked already, so a surviving policy
requires a B four using these supports, a contradiction. No fictitious
high B win is used to end play. T >=4 ensures even the lowest diagonal
member is on the board.

`frontier.py` replays only the chosen replies in ascending attack DFS,
using the original coordinate reader and a board two rows taller to
enumerate crossing diagonals. It checks the entire implied B board for
a win, separately from C++'s precomputed blocker masks. For the native
generator append the output path after the history to export a witness.

## I. Parity rays (negative synthesis experiment)

Allow B to break follow even after A at T-1. If B immediately answers
at T, mark that column pinned. Until the final virtual turn, an actual
high column consists of some invisible AB pairs, optionally B taking
the odd token, then AB pairs. Thus a high A at odd offset from T needs
a B token, and pinned columns cannot have A at even offsets. After
virtual exhaustion extra moves can change phase a second time, so retain
only the pinned T itself and the need for a B token at odd offsets.
Guard vertical triples reaching T, horizontals at T, and diagonals even
with **lowest** cell at T; unlike H there can be an A support at T-1.

`frontier/rays.cpp` uses a bounded exact-key cache (including pinned mask);
visits count misses including replacements, not unique boards. Compile
`g++ -O3 -std=c++20 -DBOARD_HEIGHT=7 frontier/rays.cpp -o ../../build/frontier/i7`,
pass the history in [rays.csv](frontier/rays.csv). No new successful roots;
do not use this exploratory model as a bound. Simple direct replacement
causes major re-expansion on 5x7.

### Empty 5x7: low-only control

The full free-reply test is already in `c9b275c` (decline, 119,182,271
visits / 248,925,850 probes). Instead of repeating it, remove only the
high attack tests. B wins were already restricted to low lines. Keep
the seventh cell of **each** column as a playable token: this is not
5x6. Pin history no longer affects the recurrence and can be omitted.
From `research/mathematical-patterns`:

```sh
mkdir -p ../../build/frontier
g++ -O3 -Wall -Wextra -Werror -std=c++20 -DLOW_ONLY -DBOARD_HEIGHT=7 frontier/rays.cpp -o ../../build/frontier/low7
timeout 90 ../../build/frontier/low7 -
```

`I-low` **passes** in [rays.csv](frontier/rays.csv), 304,929,091
visits / 793,868,504 probes (40.54 s observed, GCC 13.3). Thus rejection
depends on the high guards, not a forced low-only attack against all
free replies. This does not distinguish spurious guard failures from
real high attacks, and supplies **no** nonloss certificate for real play.

### Empty 5x7: causal parity retry

At the check **on** a low A drop, high members of a completed attack
would have to predate the drop. If the drop also supplies the last low
support of a high member, gravity forbids that. This overlap occurs
only for verticals. Skip just that target at that instant; the next A-turn
check still rejects an unpinned triple unless B has won. This gives B
the legal opportunity to pin (see [minimum example](COUNTEREXAMPLES.md)).
No horizontal or diagonal test changes. Free replies, parity and the
weaker final-turn guard are retained.

```sh
g++ -O3 -Wall -Wextra -Werror -std=c++20 -DCAUSAL -DBOARD_HEIGHT=7 frontier/rays.cpp -o ../../build/frontier/causal7
timeout 150 ../../build/frontier/causal7 -
../../build/frontier/causal7 00100102
```

`I-causal` still **declines** at the empty root (185,814,104 visits /
389,891,829 probes, 35.90 s observed). No strategy to verify. The
premature test is not the only obstruction. The historical default
remains available to reproduce I.

### Finite 5x7 is different: an independently certified upper bound

Allow A **all** actual 5x7 lines, including wins on the very last move,
but let B stop play only on a four wholly within rows 0 through 5.
No skipped pairs, no high obligations above row 6, no compulsory replies.
This is stronger than ordinary finite nonloss: ignoring a real B win
can only require extra replies. A policy for this harder game restricts
to real play by stopping at the first B win. It also answers whether
the blanket refusal to count B's top wins alone makes defense impossible:
**no**. Nothing here identifies a real top stone with a virtual token.

```sh
python3 frontier.py --finite-attack | diff -u frontier/finite.jsonl -
# Optional synthesis from scratch, not needed for proof checking:
g++ -O3 -Wall -Wextra -Werror -std=c++20 -DFINITE_ATTACK -DBOARD_HEIGHT=7 frontier/rays.cpp -o ../../build/frontier/fa7
timeout 150 ../../build/frontier/fa7 - ../../build/frontier/fa7.txt
cmp ../../build/frontier/fa7.txt frontier/5x7-empty.txt
```

`I-finite-attack` passed: 312,271,193 cache misses / 767,030,558 probes
before extraction (87.97 s **including** extraction, 256 MiB memo like
the two preceding trials). Independent coordinate replay of the [reply
stream](frontier/5x7-empty.txt) expands 1,113,449 exact A-turn boards and
checks 2,935,127 replies. It tries every legal A move, rejects A wins
before testing exhaustion and uses the low mask only for B. Missing,
illegal and surplus digits are rejected. All five first responses are
in the opening column.

**Corollary: for finite 5x7, empty, each opening x, and each same-column
answer xx are draws.** The stream supplies second-player nonloss on
every such prefix. H supplies first-player nonloss after each x, hence
also after each xx because it covers every second move. At empty, pick
any x. The matching bounds give strong score zero, not a claim about
uniqueness. This closes the finite case, **not** the odd-height family:
in taller play an invisible AB pair can put A at row 6 even if the
virtual policy later assigns the token to B.

### Hidden frontier stones alone do not explain the decline

`-DSATURATE` instead of `-DFINITE_ATTACK` (pass `-`, no output file)
credits A with **all** row-6 cells above filled low columns not pinned by
an immediate B reply. Include these at the start of the A turn and keep
the same set while checking the drop: a new support cannot create a
prior stone. This is precisely the causal subset of I for the five
verticals, two horizontals and four diagonals with highest row 6. A
four is monotone in A's assigned cells; no joint realizability assumption
is needed. B still gets only low wins. The diagnostic passed (62.85 s,
see `I-saturate` in rays.csv). Compared with `I-causal` this leaves
**twelve** additional diagonal guards (four each topping out at 7, 8
and 9). At least one matters to rejection. This is a synthesis result
for a subset of obligations, not evidence of safety above that subset.

`-DMAX_RISE=1` restores just the **four** diagonals with rows 4,5,6,7,
retaining the row-7 parity requirement (a B token in its column) and
the earlier B support races. `I-rise1` **declines** (39.59 s). Thus
even deleting every attack reaching row 8 or higher does not repair I.
One cannot attribute this to any individual diagonal yet. `MAX_RISE=0`
is `SATURATE`; `3` restores the entire causal guard. These diagnostics
are not claims of forced wins. Notably, the four row-7 endpoints are
columns 0,1,3,4, **never the center**.

## J. Separated extensions

What if only nonadjacent columns grow? With columns 0,2,4 extensible,
only two nonvertical lines can rise past row 6. Each ends at row 7 on
one edge and needs a real A token at row 6 in the adjacent short column.
Keep exact top colors in short columns and treat every pinned B token
as real. `-DSPACED` rejects any such line when its endpoint column has
a virtual B token; the first `J-024` trial declined in 11.90 s.

Add a conditional race: if A could actually occupy row 7, B at row 6
in that column was real, so include it when looking for an **earlier**
B four. Now both masks pass: `-DEXTEND=21` for 0,2,4 and `-DEXTEND=10`
for 1,3 (79.80 and 33.84 s including extraction; independent processes,
not a speed comparison). See [rays.csv](frontier/rays.csv).

### Theorem J: extend either parity of columns

Start from five columns of height 7. Choose **one** of `{0,2,4}` and
`{1,3}`. Increase heights within that set by arbitrary independent
nonnegative even amounts. Empty and **every** one-stone opening draw.
The certified replies to openings 0 through 4 are respectively `02224`
or `01234`; the resulting two-stone positions also draw. The proof does
not license mixing both sets of extensions.

**Simulation.** A attacks; B responds. Use G's odd-token simulation
on the selected columns only. Play literally through row 5 and in
every unselected column. On entry at or above row 6 in a selected
column, A spends the virtual token only at the actual ceiling; otherwise
B follows immediately and the pair changes no virtual state. B playing
a virtual token consumes the next real cell, leaving even height above
it. After virtual exhaustion B follows whenever possible and otherwise
plays any legal move. An A stone strictly above row 6 always has a B
support: if A had played that support, it would not have been at the
ceiling, so B would have answered above it. This excludes vertical wins
above 6, including during the tail.

**Information at the frontier.** If B takes a selected token immediately
after A plays row 5 in that column, B occupies real row 6 (a pin).
All pins persist. All other selected tokens consumed by B might hide
earlier A stones, so never credit them unconditionally. Stop the policy
only for B wins on literal cells or pins. To exclude A wins through row
6, give A every unpinned selected row-6 cell with all lower cells filled
before this A turn, even if B has the token. Check before and on the A
drop. Invisible pairs cannot add a new low support. A fresh low drop
cannot already have a high stone on it. Thus this checks a superset of
all real A occupations, including the actual virtual-token drop.

**Conditional win.** No adjacent columns both extend. A nonvertical
line above row 6 must therefore be a diagonal with just one higher
cell, its row-7 endpoint. An actual A there implies B at row 6, which
requires B to have consumed that column's token (an invisible pair starts
with A, not B). Its three other targets are literal: row 6 in the
neighboring short column and rows 5 and 4. Whenever they are A and the
endpoint token is B, require a B four among literal B cells, pins and
that particular support. All four had to exist **before** completion of
the A line. This implication does not terminate a branch on a fictitious
B win. It excludes only that attack. Test on entry and on the drop, so
it covers both an invisible completion and the last literal target.
After the last virtual A drop the checked literal cells, pins and token
owners never change. The same tests cover the remaining high pairs.

**Evidence.** The two streams implement the B half of the proof. The
independent checker enumerates nonvertical segments on a board one row
taller, discards cells outside the permitted geometry, and replays every
legal attack with exact `(A,B,pins)` keys. It verified 2,881,305 and
2,408,828 replies, including 5,344 and 5,218 conditional race checks
(occurrences, not distinct boards). [Raw counts](frontier/spaced.jsonl).
H supplies the opposite bound after each opening, since H already permits
independent even extensions including zero. Hence the draw statements.
For example, after `1` with mask 024 the policy chooses `2`; do not
infer the same-column continuation from a different policy.

```sh
for s in 024 13; do python3 frontier.py --spaced "$s"; done | diff -u frontier/spaced.jsonl -
# Optional regeneration, one mask per checkpoint; repeat with 10 and 13.
g++ -O3 -Wall -Wextra -Werror -std=c++20 -DBOARD_HEIGHT=7 -DEXTEND=21 frontier/rays.cpp -o ../../build/frontier/j21
timeout 165 ../../build/frontier/j21 - ../../build/frontier/j21.txt
cmp ../../build/frontier/j21.txt frontier/5x7-024.txt
```

## K. Pinned supports on adjacent extensions

Retain I's conditional support argument but include the known pins
among real B stones, both when B can actually stop and when testing for
a prior B four conditional on a high attack. `-DPIN_RACE -DMAX_RISE=1`
passes on 5x7 empty in 51.42 s. Unlike the failed `I-rise1`, this
credits B's guaranteed row-6 wins. Still a diagnostic: eight diagonal
obligations remain unchecked.
Restoring all eight (`-DPIN_RACE -DMAX_RISE=3`) declines in 17.06 s.
Restoring just the four ending on row 8 (`-DMAX_RISE=2` with the same
pin option) also declines, in 16.66 s. No need for row 9 to break K.
With actual height exactly 9 (`-DTWO_EXTRA` added to the rise-2
experiment), an A at row 8 before virtual exhaustion is a ceiling
move. It cannot be hidden, so exclude columns where B took that token
before the last turn; on a low completing drop require an already
played A token there. Keep the conservative tail test. Still declines
in 16.74 s. CSV dimensions refer to the virtual board.
`-DOMIT_TAIL` added to this special case **passes** (28.99 s). This
deletes tests strictly above row 6 on the last virtual A turn, including
possible earlier hidden attacks. It is an optimistic control **only**.

`-DEXACT_TAIL` **instead of** `-DOMIT_TAIL` declines (18.37 s). At
a rejected last A turn on actual 5x9, all virtual holes but one token
are gone. Expand each column at rows 6,7,8 as follows, bottom up:

* A token: `ABA` (A can take the token only at ceiling).
* B token: `B..`, `BAB` or `ABB`; pins exclude `ABB`.
* Unspent token: `...` or `AB.`.

At most 162 assignments and 11 holes. Require B nonloss in **all**
assignments, not a single favorable one. Count existing B wins, reject
an unopposed existing A win, otherwise solve literal play by minimax.
B can see the physical board, so different continuations are allowed.
The assignments can overapproximate reachable positions: independent
column choices forget when pairs could have been inserted. Exact refers
only to each literal minimax, **not** to the abstract policy or 5x9
root. Simply fixing the tail while keeping this information loss is
not enough. Next try recording the first invisible pair before a later
B token, so a delayed but genuinely first B at row 6 is recognized.

Checked `defend` under UBSan against `Game(5,9).exact` in both roles on
the 202 positions from `sample(953,320,34)` with no previous win (128
winning, 34 drawing and 40 losing from the mover's perspective). For
coordinate boards `a,b` packed with stride 10, `defend(a,b,true)` must
equal `score <= 0`, `defend(b,a,false)` must equal `score >= 0`.

```sh
g++ -O3 -Wall -Wextra -Werror -std=c++20 -DBOARD_HEIGHT=7 -DPIN_RACE -DMAX_RISE=2 -DTWO_EXTRA -DEXACT_TAIL frontier/rays.cpp -o ../../build/frontier/tail
timeout 215 ../../build/frontier/tail -
```
