**Web UI: https://christophesteininger.github.io/c4**

[![Build](https://github.com/ChristopheSteininger/c4/actions/workflows/ci.yaml/badge.svg?branch=master)](https://github.com/ChristopheSteininger/c4/actions/workflows/ci.yaml?query=branch%3Amaster)

Connect 4 on a 7x6 board was first
[solved](https://en.wikipedia.org/wiki/Solved_game) in 1988 independently by
James D. Allen and Victor Allis. John Tromp solved the game for all board sizes where
width + height $\leq$ 15 in 2006, and solved the 8x8 case in 2015.

I've extended these results by solving the game on all board sizes where $w$ + $h$
= 16, as well as some board sizes where $w$ + $h$ $\geq$ 17.

## Results

[Four-column search reductions](research/four/README.md): a constructive draw
certificate, exact-score validation, and cold-search measurements. The
experimental `FOUR_REPLY` option is off by default.
The [wider-board follow-up](research/wide/README.md) tests a separate
`LOCAL_REPLY` bound on five and seven columns.
The [five-column study](research/five/README.md) separates the even-height
nonloss proof from exact opening values and measures cold in-play cutoffs.

### Outcome

The table below shows which player will win of a game of Connect 4 if both players play
perfectly on different board sizes. 1<sup>st</sup> means the first player to move can
guarantee a win, while 2<sup>nd</sup> means the second player to move can guarantee a win.
On some board sizes, neither player will be able to force a win, in which case the outcome
will be a draw.

| Width &rarr; <br> Height &darr; |    4 |    5 |              6 |              7 |              8 |              9 |             10 |             11 |             12 |
| ------------------------------- | ---- | ---- | -------------- | -------------- | -------------- | -------------- | -------------- | -------------- | -------------- |
|                           **4** | Draw | Draw | 2<sup>nd</sup> | Draw           | 2<sup>nd</sup> | 2<sup>nd</sup> | 2<sup>nd</sup> | 2<sup>nd</sup> | 2<sup>nd</sup> |
|                           **5** | Draw | Draw | Draw           | Draw           | 1<sup>st</sup> | 1<sup>st</sup> | 1<sup>st</sup> | 1<sup>st</sup> |
|                           **6** | Draw | Draw | 2<sup>nd</sup> | 1<sup>st</sup> | 2<sup>nd</sup> | 2<sup>nd</sup> | 1<sup>st</sup> |
|                           **7** | Draw | Draw | 1<sup>st</sup> | Draw           | 1<sup>st</sup> | 1<sup>st</sup> |
|                           **8** | Draw | Draw | 2<sup>nd</sup> | 1<sup>st</sup> | 2<sup>nd</sup> |
|                           **9** | Draw | Draw | 1<sup>st</sup> | Draw           | 1<sup>st</sup> |
|                          **10** | Draw | Draw | 2<sup>nd</sup> | 1<sup>st</sup> |
|                          **11** | Draw | Draw | 1<sup>st</sup> |
|                          **12** | Draw | Draw | 2<sup>nd</sup> |
|                          **13** | Draw | Draw |

### Last Move

The table below shows the *move* on which the game will end if both players are perfect.
An entry such as "53" for the 8x7 board means the game will end on the 53<sup>rd</sup>
move. With the results from the above table, this means the 1<sup>st</sup>
player can always force a win on move #53 if the second player plays perfectly. If the second
player in an 8x7 game is not perfect, then the first player can always force a win
before move #53.

| Width &rarr; <br> Height &darr; |  4 |  5 |  6 |  7 |  8 |  9 | 10 | 11 | 12 |
| ------------------------------- | -- | -- | -- | -- | -- | -- | -- | -- | -- |
|                           **4** | 16 | 20 | 24 | 28 | 32 | 36 | 40 | 44 | 48 |
|                           **5** | 20 | 25 | 30 | 35 | 39 | 41 | 47 | 51 |
|                           **6** | 24 | 30 | 36 | 41 | 48 | 52 | 59 |
|                           **7** | 28 | 35 | 41 | 49 | 53 | 55 |
|                           **8** | 32 | 40 | 48 | 55 | 62 |
|                           **9** | 36 | 45 | 53 | 63 |
|                          **10** | 40 | 50 | 60 | 69 |
|                          **11** | 44 | 55 | 63 |
|                          **12** | 48 | 60 | 72 |
|                          **13** | 52 | 65 |

## Building

Build using CMake. Run these commands in the root dir to compile and solve
Connect 4 on the standard 7x6 board from scratch (i.e. no precomputed data).
This will only take a few seconds.

```
$ cmake --preset optimise
$ cmake --build --preset optimise
$ out/optimise/c4
```

On Windows, the repo can be imported as a Visual Studio CMake project.

Adjust the values in [src/solver/settings.h](./src/solver/settings.h) then recompile
to set the size of the board, number of threads, memory usage, and more. Increasing
number of threads and memory usage to the maximum available on your machine will reduce
solve time significantly. The board size, thread count, and table size can also be set
at build time without editing source files:

```
$ cmake --preset optimise -DBOARD_WIDTH=7 -DBOARD_HEIGHT=5
$ cmake --build --preset optimise
```

For odd-height boards, `-DODD_HEIGHT_PAIRING=ON` enables an experimental
upper bound based on paired replies. It is off by default. See the
[proof, counterexamples and benchmark results](research/pairing/README.md).
With pairing enabled for a board, `-DCAPPED_PAIRING=ON` also tries one reply
plan on an odd number of empty cells. See the [threat-cap experiment](research/pairing/cap.md).

Increasing the board size will exponentially increase the difficulty of the solve, so
solve times will increase quickly if the board size is changed. For example, on my machine
solving the 7x6 board takes 3 seconds while the 7x9 takes ~16 hours.

Compiling will generate six executables:
1. **c4**: Solves a single position then prints the result and search statistics. Used
to generate the tables above.
2. **play**: Interactive program to play against the solver.
3. **test**: Runs unit tests, then tests and benchmarks the solver using positions
with independently verified scores.
4. **book**: Generates an opening book by solving all positions up to a set depth.
5. **random**: Generates random games for testing and benchmarking.
6. **benchmark**: Measures a single position and validates its score and best move.

The native **benchmark** driver
accepts a sequence of zero-based column digits (boards up to 10 columns) and an
expected strong score from the side to move. It reports a cold solve followed by
a warm solve, then checks that the returned legal move achieves that score.
Run each repetition in a fresh process for a cold table:

```
cmake --preset optimise -DNUM_THREADS=1 -DNUM_TABLE_ENTRIES=8388617
cmake --build --preset optimise --target benchmark
out/optimise/benchmark 02601 3
```

Keep the board, compiler flags, thread count, table size and book settings the
same when comparing builds. Measure memory and CPU time externally, e.g. with
`/usr/bin/time -v` on Linux.

For an opt-in, read-only **binary opening book** for exact score plus one
optimal column, see the [generator, format, and measured budget comparison](research/opening-book/README.md).
This is independent of the legacy CSV `book` executable and does not occupy TT slots.

### Web UI builds

`cmake -DMODE=WASM` builds the browser (Emscripten) version of the solver as a
modularized WASM module. The module factory name (`WASM_EXPORT_NAME`), initial
memory (`WASM_INITIAL_MEMORY`), output directory (`JS_OUTPUT`), and the
settings overrides above can all be passed on the command line, so one source
tree can produce solvers for many board sizes which can be loaded side by side
on one page. Each page receives results through the module-scoped
`Module.onSolverMessage` callback, so replies never leak between tabs or
between modules.

[scripts/build-wasm-variants.sh](./scripts/build-wasm-variants.sh) builds every
rectangular board with at least 4 columns, at least 4 rows, and at most 35
cells (14 variants, both orientations where they qualify) into separate
`<width>x<height>/wasm/` directories. The builds are strong solvers, use
browser-safe memory settings (64 MB transposition table in 128 MB of initial
memory), and preload no opening book, so no `solver.data` file is required.

```
$ source /path/to/emsdk/emsdk_env.sh
$ ./scripts/build-wasm-variants.sh [output-root] [sizes...]
```

## Credits

This solver expands on the work of two others:
* [John Tromp](https://tromp.github.io/c4/c4.html)
* [Pascal Pons](https://github.com/PascalPons/connect4)
* [Guido Zuidhof](https://github.com/gzuidhof/coi-serviceworker) - COOP and COEP workaround for GitHub pages.
