# Series 3: making the first pair visible

**Every empty 5xH board with H >= 4 draws.** An optimal opening
is center for H=4 and either edge for H>=5. On **every odd H >= 5**
every opening draws. This follows from the checked strategies below,
not induction on a list of scores. The evidence is independent of the
queried height. Same-column answers are not assumed optimal in general.

## L. Promote the first pair to the colored board

**Theorem. Every odd 5xH with H >= 7 draws from empty and after every
opening.** At H=7 use the [finite defense](frontier.md). At H>=9 use
the following three policies (columns numbered from zero):

| Opening | B response | Strategy | A-turn states | A attacks |
|---|---|---|---:|---:|
| 0 or 4 | same | `00` or its reflection | 181669 | 626301 |
| 1 or 3 | 2 | `12` or its reflection | 175423 | 590134 |
| 2 | 2 | `22` | 113221 | 384670 |

These give second-player nonloss **against every first move**. The
[H policies](frontier.md) give first-player nonloss after **each**
first move, hence after any legal response. Both bounds therefore meet
at the empty root, at every x, and at the displayed two-move positions.
The strong score there is exactly zero. No uniqueness is asserted.
For H>=9 the same conclusions hold even with arbitrary independent
even extensions of the height-9 columns: reflect a strategy on its
uniform base **before** extending. No inference about mixed heights
with some columns still at seven.

[K](frontier.md#k-pinned-supports-on-adjacent-extensions) lost the
distinction between B actually occupying row 6 and B consuming a token
after an invisible AB pair. Store rows 6 and 7 literally instead. With
at least nine cells per column, A entering an untouched high region
cannot be at ceiling. B may answer above (or win immediately), and A
can spend the virtual token only at row 8. B entering an untouched
region now always owns row 6, even on a delayed reply. The state and
any witness must distinguish all these cases. A negative synthesis
will not imply a forced loss.

Try empty 5x9 with mandatory follow at 6,7, then relax row 6 if needed.
The older G failure on 5x9 mandated replies starting at **4**; do not
repeat it. Use the H crossing test at 8 and exact keys, with one
independent synthesis unit per opening up to reflection. Keep the
production solver, previous benchmarks and certificates unchanged.

### Center checkpoint

`22` **passes**. The [stream](visible/22.txt) was independently
checked on 113,221 A-turn positions, including 24,153 sealed states.
Thus after center opening and same-column answer the second player
can avoid loss at all odd heights >=9. With H's opposite bound and
the finite height-7 result this proves draws at `2` and `22` for
every odd height >=7.

`00` also **passes** (3.26 s including export). Replacing `22` by
`00` in the commands below independently checks 626,301 attacks and
314,135 digits. By reflection this settles `0`, `4`, `00`, `44` as
draws on the same family. `11` **declined** (3.63 s), which says nothing
about an optimal reply to `1`. All counts are native single-worker
observations; `00` and `11` ran concurrently in separate processes.

`12` **passes** (1.55 s including export) while `10` declined (3.24 s,
separate concurrent process). Independently replayed all three successful
streams: 470,313 states, 1,601,105 attacks and 815,986 explicit replies
summed across prefixes. The proof does not rely on a failure of `11`
or `10`. No need to test the other replies to prove nonloss.

### Why the compressed witness suffices

Apply [H's argument](frontier.md) with T=8, plus compulsory follow
at row 6. On an A drop at 6 or 7 B must answer above **unless** B
wins immediately in rows 0..7. Thus all real A stones at or above 8
have B directly underneath. The pre-turn and on-drop H checks still
apply. The low board and token availability are enough: no test uses
the color of a spent token. If A consumed one, the real column is full;
if B consumed it, there may be extra AB pairs, already covered by H.
The state is low A plus all five height headers; low B is determined.

**Sealed continuation.** At an A turn let U be the bottom cells and
the low cells directly above old A stones. If every nonvertical segment
touching the low board and meeting U contains a low B, and A cannot win
immediately below T, B may abandon the virtual policy and always follow
above A when possible (otherwise make any legal drop). Indeed a putative
nonvertical A four cannot touch U. Below T, its supports were old B
or were empty: A occupying an empty support would have elicited B on
the target. At or above T the same support property already holds by H
and persists under follow. The four B supports win strictly earlier.
A low vertical needs either an immediate win or two consecutive new A
stones; the latter is impossible. A vertical reaching T is excluded by
the high support property. This argument concerns real cells, not
the colors of virtual tokens. For the seal one need only inspect
segments through row T+2: higher ones cannot meet U.

`visible.py` enumerates coordinate lines independently, checks H on
entry and after each legal attack and rejects low A wins even at sealed
states. Else, omit digits only for exhaustion or an available immediate
low B win, checked by trying every legal reply. Read one B digit for
each remaining attack in ascending-column DFS, expanding each exact
state once. Require legal replies, mandatory follow, and exact stream
length. The generator's move filters and cache are not trusted.

```sh
# From research/mathematical-patterns, assertions enabled
set -eo pipefail
for p in 00 12 22; do python3 visible.py "$p" | diff -u "visible/$p.json" -; done
mkdir -p ../../build/visible
g++ -Wall -Wextra -Werror -O3 -std=c++20 visible.cpp -o ../../build/visible/L
timeout 115 ../../build/visible/L 22 ../../build/visible/L22.txt
cmp ../../build/visible/L22.txt visible/22.txt
```

One prefix per bounded checkpoint. [Synthesis rows](visible.csv)
count cache misses (including re-expansions), total probes, and
seal exits before extraction. Two exact 64-bit keys per bucket including
result and replacement priority, 512 MiB total; one worker. First run:
3.29 s for `22` including export, not a solver speed comparison.

## Even bases

Use `-DBOARD_HEIGHT=8` (`L8`) or 10 (`L10`), with one opening digit:
now B is the **first** player. L mandates follow at H-3,H-2.
M adds `-DLAST_ONLY` to mandate only H-2, still using H's high guard.
L8 declined `2` and `0`. The earlier G failures began at H-5; the
earlier H search tested height 6, not 8. Use `--height 8` or `10` and
for M `--last-only` in the coordinate reader. The CSV model `L`
without a height denotes the original height-9 run.

**Theorem M. Every even 5xH, H >= 8, draws from empty and after
opening an edge.** M8 still declined `2` but passed `0` (6.41 s with
export). Apply H's extension argument with T=7 and the seal proof
above. B is now the **first** player, replying to every second-player
move. The [stream](visible/8-0.txt) expands 598,587 states, with
1,961,305 attacks, 1,068,029 explicit replies and 103,923 seals.
This supplies first-player nonloss after `0` and by reflection `4`.
G's already checked empty 5x6 policy proves second-player nonloss
against all openings for all even H >= 6; it replies `0` to `0` and
`4` to `4`. Thus `00` and `44` also draw. Both proofs allow independent
even extensions from the height-eight base. The M8 failure at `2` is
**not** evidence that center loses. Not every even opening draws.
L10 also declined `2` (21.61 s, 110,748,204 cache misses).
M10 declined it as well (49.91 s, 266,791,748 misses). A real finite
center draw at height ten does not supply a lifting strategy. Keep it
out of the uniform even opening shortcut.

```sh
python3 visible.py --height 8 --last-only 0 | diff -u visible/8-0.json -
g++ -Wall -Wextra -Werror -O3 -std=c++20 -DBOARD_HEIGHT=8 -DLAST_ONLY visible.cpp -o ../../build/visible/M8
timeout 100 ../../build/visible/M8 0 ../../build/visible/M8-0.txt
cmp ../../build/visible/M8-0.txt visible/8-0.txt
```

## Closing the small bases

The original finite scores were known. To make both bounds independently
checkable, [five small finite streams](visible/finite.jsonl) add only
the missing witnesses. These are ordinary complete-attack strategies;
there is **no** extension argument from a finite-only stream.

| Height | B defense from empty (second player) | B defense after an opening (first player) |
|---|---|---|
| 4 | finite `-` | finite `2` |
| 5 | finite `-` | H after `0`,`1` and mirrors; finite `2` |
| 6 | G from height 6 | finite `0` and mirror |
| 7 | series 2 finite `-` | H for every opening |
| odd >=9 | L after selecting a response to x | H for every opening |
| even >=8 | G from height 6 | M after `0` and mirror |

At each height the second player has a defense against **every**
first move; the first player has at least one opening safe against
**every** reply. Neither can force a win. The score is zero at empty,
at each indicated nonlosing opening and after the corresponding
certified reply. G, H and the finite height-seven stream are from
[proofs.md](proofs.md) and [frontier.md](frontier.md).

```sh
python3 visible.py finite | diff -u visible/finite.jsonl -
# Optional regeneration; use each height and prefix in visible/finite.csv.
g++ -O3 -std=c++20 -Wall -Wextra -Werror -DBOARD_WIDTH=5 -DBOARD_HEIGHT=6 -DFINITE_ONLY lift.cpp -o ../../build/visible/finite6
../../build/visible/finite6 0 ../../build/visible/finite-6-0.txt
cmp ../../build/visible/finite-6-0.txt visible/finite-6-0.txt
```

## Constant-size opening rule

`five.h` takes height and a history, not a TT entry. `-` denotes empty.
For one drop use only openings where both sides have a verified nonloss
policy. For two drops require **exactly** the recommended reply, then
use the first player's strategy response to it. The second player's
strategy already handles every continuation from that prefix. Thus this
third move also attains zero. For example, at odd heights >=9, `1` is
answered by `2`, and `12` by `2` from H's `1` policy. At height 5,
reflect the finite `0` defense to get a symmetric recommendation for
`4`; the stored stream need not itself choose symmetrically. At even
heights >=8 the first digit of M8 answers `00`: no immediate win,
seal or full board at the first attack, which is column 0.

The function requires no search, TT, board-sized allocation, stream
load or initialization. It is used only in the `five` mode of the
isolated research probe after history validation. Anything outside
this proved domain falls back to normal `score_move`, including `1`
on 5x8. No change to the production solver, book or cancellation path.
`openings.py` checks decisions against the verified streams' first
choices on 2,080 combinations (heights 3..13, 1000000, 1000001;
all histories through three drops and malformed inputs). It also
checks the score of all recommended positions and children on heights
4..8 (50 distinct native queries); tied move identities need not agree.

```sh
python3 build.py master 5x4 5x5 5x6 5x7 5x8 5x9 5x10 5x12
python3 build.py lab 5x5 5x7 5x8 5x9 5x10 5x12
python3 openings.py
python3 openings.py --measure visible/timing.jsonl
```

One JSONL row per fresh process including cold and warm results or an
explicit timeout. Use the same path to resume, a fresh path to replicate.
