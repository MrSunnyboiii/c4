# Reproduction and checkpoints

Start at master `8615ccc331929fdfd5af3f50a97daed7df37d87c` plus this
research directory. Linux, Python 3.12 standard library (3.10+ syntax),
GCC 13.3, Bash. Do not use Python `-O`. From the repository root:

```sh
cd research/mathematical-patterns
out=../../build/patterns
mkdir -p "$out"
python3 verify.py | diff -u policies.jsonl -
python3 verify.py --opening 1000000 3
python3 falsify.py | diff -u shortcuts.json -
python3 discover.py "$out/discovery.db"
```

`verify.py` reads digits only. To synthesize missing streams in a fresh
copy use `python3 verify.py --generate`. The native generator needs no
solver headers. To reproduce an individual positive or negative row
of `lift.csv`, compile for its dimensions and pass its prefix (`-` empty):

```sh
g++ -std=c++20 -Wall -O3 -DBOARD_WIDTH=4 -DBOARD_HEIGHT=8 lift.cpp -o "$out/lift"
"$out/lift" 0 "$out/0.txt"
cmp "$out/0.txt" certificates/4x8-0.txt
"$out/lift" 1
```

Omit the output path for a negative experiment. Use `-DFINITE_ONLY` for
4x4, 4x5 and 4x6 streams only (not the restricted 4x6 trial in lift.csv).
Each prefix is an independent synthesis unit. The large 5x9 negative
trial used a 55 s timeout and 2,200,000 KiB virtual-memory ceiling.
No need to repeat it to check any positive result.

`discover.py` calls `../pairing/oracle.py` for coordinates and unpruned
scores. SQLite `batches` holds 4,096-row JSON batches ordered by history
length, then digits. A terminal row is history and score; a live row is
history, reflected full and absorbed keys, pooled key, canonical score
and all move values, feature counts and failed implications. Compare
`discovery.json` except for `dag.ns`. The separate DAG solver uses only
the residual description. Resume by passing the same database.

## Five-column frontier certificates

Series 2 starts at `422ffbe` (merged master). From
`research/mathematical-patterns`, use Python with assertions enabled:

```sh
set -eo pipefail
python3 frontier.py | diff -u frontier/policies.jsonl -
python3 frontier.py --finite-attack | diff -u frontier/finite.jsonl -
for s in 024 13; do python3 frontier.py --spaced "$s"; done | diff -u frontier/spaced.jsonl -
```

These independently read H's three openings, the finite empty 5x7
defense, and J's two sets of extensions. No native binary needed. In
`frontier/5x7-024.txt` and `5x7-13.txt` the digits name **columns that
may grow**, not opening histories. The proof, synthesis flags and
diagnostics are in [frontier.md](frontier.md). Resume at the first
missing experiment, not the first row in `frontier/rays.csv`. Use
separate scratch output paths: the generator writes a reply stream
only on success; the CSV success bit, not file existence, reports the
run's outcome. Never promote a partial or unverified stream.

## All-height five-column theorem

Series 3 starts at `fa1002a`. From `research/mathematical-patterns`
these verify every bound in the [case table](visible.md#closing-the-small-bases)
without native search or regenerated data. The first three commands
after `set` include older G/H and finite defenses. Use Bash and Python
with assertions enabled:

```sh
set -eo pipefail
python3 verify.py | diff -u policies.jsonl -
python3 frontier.py | diff -u frontier/policies.jsonl -
python3 frontier.py --finite-attack | diff -u frontier/finite.jsonl -
python3 visible.py finite | diff -u visible/finite.jsonl -
for p in 00 12 22; do python3 visible.py "$p" | diff -u "visible/$p.json" -; done
python3 visible.py --height 8 --last-only 0 | diff -u visible/8-0.json -
```

The last four policies ignore spent token colors in visited keys and
omit forced exits. `verify.py` alone cannot read them. For optional
synthesis see [visible.md](visible.md); the separate [native checks
and interleaved runs](visible.md#constant-size-opening-rule) require
GCC. The benchmark scripts resume JSONL rows, not individual searches.

## Complete rule audit

```sh
python3 build.py dense 4x4 4x5 5x4 5x5
for s in 4x4 4x5 5x4 5x5; do
    "$out/$s-dense" "$out/$s.records" || break
done
```

Compare with `dense.csv` excluding its header. `dense.cpp` checks each
terminal with coordinate segments through the last drop, explores **all**
legal children and indexes exact values by mixed-radix column strings.
It does not call the solver for values. A parallel `Position` copy only
supplies proposed tests. No symmetry folding or alpha-beta. Reuses the
indexing idea in `research/five/mini.cpp` at `5896266`. The largest memo
has 992,436,543 bytes. Allow ~1 GiB RAM and 610 MB scratch disk. Completed
states are journaled postorder with counts; a torn final record is ignored.
The replayed counts include terminals but rule applications exclude them.
Do not reuse native `.records` across shapes, ABIs or rule changes.

## Integrated validation and timing

`build.py` feeds a generated unity translation unit directly to GCC. No
edits to `src`, build defaults, test corpus or bindings. It asserts unique
source insertion points against the audited baseline. `master` has no
hooks. `lab` enables odd pairing and caps; bit mask 1 tips, 2 brackets,
4 nonnegative races, 8 negative deadlines (including their race check).
0 is the pairing control. `reply` also enables the existing four/local
option. `profile` is a **separate**, clock-instrumented build. One worker
only; experimental counters are not concurrent. Example:

```sh
shapes="4x8 4x10 5x5 5x6 5x8 6x6 7x5 7x6 8x5 8x6 9x5 5x12"
python3 build.py master,lab,profile $shapes
python3 build.py reply 4x8 4x10 5x5 7x5
python3 build.py lab 4x4 4x5 5x4 6x10
python3 build.py sanitize 4x4 5x12
python3 build.py cancel 4x10 7x6
echo - | "$out/4x10-lab" bench 15
echo - | timeout 15 "$out/4x10-cancel" cancel
echo 640210 | timeout 15 "$out/7x6-cancel" cancel
python3 check.py "$out/checks.jsonl"
python3 check.py --mode sanitize "$out/checks.jsonl" 4x4 5x12
python3 check.py --mode reply "$out/checks.jsonl" 4x8 4x10 5x5 7x5
diff -u checks.jsonl "$out/checks.jsonl"
```

`bench` reads one root and emits cold then warm CSV in `bench.FIELDS`
order plus `PROFILE` when instrumented. `check` accepts multiple lines
with TT reuse. It returns history, score, move; live lab rows also give
bracket success, pair upper bound (MAX_SCORE on decline) and removed
column mask. Expected cancellation smoke output ends in `resumed,0` and
`resumed,2`; uses the existing pairing probe. These are observations,
not a proof of thread safety. `check.py` batches 4,096 roots and saves
completed shape/mode results. Rectangular subtrees and their reflections
are **cases**, not deduplicated across roots. 192 seeded mirrored samples
per larger shape have at most nine holes. 5x12 and 6x10 require 128 bits.

```sh
python3 bench.py "$out/timing.jsonl"
python3 bench.py --extension "$out/extension.jsonl"
python3 report.py --input "$out" --verify "$out/moves.jsonl"
python3 report.py --input "$out" > "$out/summary.csv"
python3 report.py | diff -u summary.csv -
```

Compare complete rows by experiment, shape, history, arm, repetition
and pass, not elapsed numbers. Use a quiet machine. `bench.py` journals
each cold/warm process or timeout, `report.py --verify` each distinct
recommended move. Restart with the same path; only use a new, empty
output directory for a new experiment. Never combine changed binaries,
protocols or datasets with an existing journal. `journal.py` is for a
single writer, repairing only an incomplete final line. The original
profile command and interpretation are in [BENCHMARKS](BENCHMARKS.md).
