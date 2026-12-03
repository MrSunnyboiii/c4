# Reproducing the ordering experiment

Run from the repository root. Production source is the merged `ae8c91bad079a36f50ceceb6376f03597640c13c`. The standalone CMake project patches **build-directory copies only**. `base` uses the real unmodified search source. CMake 3.21+, a C++20 compiler, `patch`, and Python 3.10+ are required. No third-party Python packages. Save output separately when replicating; do not overwrite the original data.

## Linux native (also the Mac ARM64 instructions)

On Mac, first `export CXX="$(xcrun -f clang++)"` and use fresh build directories. Use the same Apple Clang and flags in both arms. Omit Linux `taskset`; do not compare raw times between platforms. The probe converts Mac `ru_maxrss` from bytes to KiB. `/usr/bin/time -l` can also measure the whole process, including initialization. Mac measurements have not been made.

```sh
R=research/ordering
mkdir -p out
python3 "$R/manifest.py" | cmp - "$R/cases.json"
for wh in '7 5' '8 5' '9 5' '7 6' '8 4'; do
  set -- $wh
  for arm in base profile candidate candidate-profile; do
    sh "$R/build.sh" "$1" "$2" 1 "$arm"
  done
done
python3 "$R/run.py" --split discovery --arms base --out out/discovery-base.jsonl
python3 "$R/run.py" --split discovery --arms profile --modes best --out out/discovery-profile.jsonl
python3 "$R/analyze_profile.py" out/discovery-profile-logs > out/profile-summary.json
python3 "$R/run.py" --split discovery --arms candidate --out out/discovery-candidate.jsonl
python3 "$R/run.py" --split held --arms base candidate --repeat 5 --out out/held-one.jsonl
for wh in '7 5' '7 6'; do
  set -- $wh
  for arm in base candidate; do sh "$R/build.sh" "$1" "$2" 2 "$arm"; done
done
python3 "$R/run.py" --split held --arms base candidate --repeat 5 --workers 2 \
  --boards 7x5 7x6 --out out/held-two.jsonl
python3 "$R/run.py" --split discovery --arms candidate-profile --modes best --out out/candidate-profile.jsonl
python3 "$R/analyze_profile.py" out/candidate-profile-logs > out/candidate-profile-summary.json
python3 "$R/run.py" --split discovery --arms profile candidate-profile --modes best \
  --profile-budget 60 --out out/calibration.jsonl
python3 "$R/analyze_profile.py" out/calibration-logs --arm profile > out/calibration-base.json
python3 "$R/analyze_profile.py" out/calibration-logs --arm candidate-profile > out/calibration-candidate.json
python3 "$R/verify.py" references > out/order-reference.json
cmp "$R/reference.json" out/order-reference.json
python3 "$R/verify.py" results out/discovery-base.jsonl out/discovery-candidate.jsonl \
  out/discovery-profile.jsonl out/candidate-profile.jsonl out/calibration.jsonl out/held-one.jsonl out/held-two.jsonl
python3 "$R/report.py" out/held-one.jsonl
python3 "$R/report.py" out/held-two.jsonl
```

In the recorded Linux run, prefix one-worker timings with `taskset -c 0`, two-worker timings with `taskset -c 0,1`. The affinity must match the available allocation. Do not run competing trials concurrently. `CMAKE=/path/to/cmake` overrides the executable; `BUILD_JOBS` limits the build. GCC release flags were `-O3 -DNDEBUG -std=c++20`, no LTO, with the same unity build in both arms. All four builds enforce `ODD_HEIGHT_PAIRING=OFF, CAPPED_PAIRING=OFF, HORIZON_WINDOWS=OFF` (the last is an experiment guard; there is no production horizon code). Strong scoring on, 8,388,617 entries, no book, saved table, huge pages or progress printing. Do not use the historical `pairing/bench.py` modes as ordering arms.

```sh
for wh in '4 4' '7 5' '8 5' '9 5' '7 6' '8 4' '11 5'; do
  set -- $wh
  for arm in base candidate; do sh "$R/build.sh" "$1" "$2" 1 "$arm" probe unit check_values; done
  LC_ALL=C "out/order-${1}x${2}-1-candidate/unit" --light
  python3 "$R/verify.py" oracle base candidate --board "${1}x${2}"
done
for t in 1 2; do
  sh "$R/build.sh" 7 5 "$t" candidate check_values
  printf '620600\n' | "out/order-7x5-$t-candidate/check_values" cancel
done
```

Sanitizers and the survivor permutation assertion are **not** release timing builds:

```sh
cmake -S "$R" -B out/order-asan -DARM=candidate -DBOARD_WIDTH=11 -DBOARD_HEIGHT=5 \
  -DNUM_THREADS=1 -DODD_HEIGHT_PAIRING=OFF -DCAPPED_PAIRING=OFF -DHORIZON_WINDOWS=OFF \
  -DCMAKE_BUILD_TYPE=Debug -DCMAKE_UNITY_BUILD=ON -DCMAKE_UNITY_BUILD_BATCH_SIZE=20 \
  '-DCMAKE_CXX_FLAGS_DEBUG=-O1 -g1 -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer'
cmake --build out/order-asan --parallel 1 --target unit check_values
LC_ALL=C out/order-asan/unit --light
python3 research/pairing/oracle.py validate 11 5 --sample 256 --min-ply 47 --seed 238108 \
  --independent --candidate out/order-asan/check_values --baseline out/order-11x5-1-base/check_values
```

For TSan configure the same project in `out/order-tsan-base` and `out/order-tsan-candidate` with the respective `ARM`, `BOARD_WIDTH=7`, `BOARD_HEIGHT=5`, `NUM_THREADS=2`, and `-O1 -g1 -fsanitize=thread -fno-omit-frame-pointer` instead of the ASan flags. Build `--target probe` and run `printf '620600\n' | TSAN_OPTIONS=halt_on_error=1 out/order-tsan-base/probe best`, then the candidate. A nonzero race report is expected; which shared access is reported first can vary.

## Browser / WASM (unverified)

Use an activated emsdk and a pthread-capable browser. These are experimental copies of two **shipped board shapes**, not a change to the website. `best` uses the production `solve_async` callback; the research-only `exact_async` returns one exact score without extracting a move. Module initialization is timed separately. Each game has a fresh `Solver`; the same table is retained for every turn and every legal child in the game. Timings here include the asynchronous JS/WASM boundary, unlike native timings. The browser checks results against the complete frozen reference outside each timed turn.

```sh
source /path/to/emsdk/emsdk_env.sh
for wh in '7 5' '8 4'; do
  set -- $wh
  for arm in base candidate; do
    d="out/web-${1}x${2}-$arm"
    emcmake cmake -S research/ordering -B "$d" -DARM="$arm" -DBOARD_WIDTH="$1" \
      -DBOARD_HEIGHT="$2" -DNUM_THREADS=1 -DODD_HEIGHT_PAIRING=OFF -DCAPPED_PAIRING=OFF \
      -DHORIZON_WINDOWS=OFF -DCMAKE_BUILD_TYPE=Release '-DCMAKE_CXX_FLAGS_RELEASE=-O3 -DNDEBUG'
    cmake --build "$d" --parallel 2 --target web
  done
done
python3 research/ordering/serve.py
```

Open `http://127.0.0.1:8000/research/ordering/browser.html?board=7x5&arm=base&mode=children`. The page emits JSON for the actual held-out traces. Repeat for `arm=candidate`, `mode=best`, and `board=8x4`, five alternating pairs with fresh pages, one page measuring at a time. Record browser/emsdk version and hardware; stop and mark unfinished if a page exceeds the chosen budget. Do not report a module build as a browser measurement.

## Hyak (unverified)

From a checkout with the research files, a GCC/CMake module environment, and configured `$ACCOUNT` and `$PARTITION`:

```sh
for t in 1 2 4; do
  sbatch --nodes=1 --ntasks=1 --cpus-per-task="$t" --mem=4G --time=02:00:00 \
    --account="$ACCOUNT" --partition="$PARTITION" <<'JOB'
#!/bin/bash
set -eu
cd "$SLURM_SUBMIT_DIR"
export BUILD_JOBS="$SLURM_CPUS_PER_TASK"
export SRUN_CPUS_PER_TASK="$SLURM_CPUS_PER_TASK"
R=research/ordering
for wh in '7 5' '8 5' '9 5' '7 6' '8 4'; do
  set -- $wh
  for arm in base candidate; do
    srun --cpu-bind=cores sh "$R/build.sh" "$1" "$2" "$BUILD_JOBS" "$arm"
  done
done
out="out/hyak-order-$SLURM_JOB_ID.jsonl"
srun --cpu-bind=cores python3 "$R/run.py" --split held --arms base candidate \
  --repeat 5 --workers "$BUILD_JOBS" --out "$out"
srun python3 "$R/verify.py" results "$out"
srun python3 "$R/report.py" "$out"
JOB
done
```

Each build/search runs inside a single allocation; never time two arms on the same cores simultaneously. The same per-family deadlines are in `run.py`; a slow opening is marked `unfinished`, not assigned a score.
