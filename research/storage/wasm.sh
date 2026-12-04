#!/bin/sh
# Standalone Node timing harness, not a browser page or transfer benchmark.
set -eu
w=${1:?width} h=${2:?height} arm=${3:?OFF or ON}
dir="out/storage-wasm-$w-$h-8388617-$arm"
mkdir -p "$dir"
set --
case "$arm" in
    OFF) ;;
    ON) grep -q C4_LOCAL_TABLE_TIER src/solver/table.cpp || { echo "Apply tier.patch first" >&2; exit 1; }
        set -- -DC4_LOCAL_TABLE_TIER ;;
    *) exit 2 ;;
esac
"${EMXX:-em++}" -std=c++20 -O3 -flto -DNDEBUG -pthread -sPTHREAD_POOL_SIZE=1 \
    -sINITIAL_MEMORY=134217728 -sWASM_BIGINT=1 -sWASM_ASYNC_COMPILATION=0 \
    -sENVIRONMENT=node -sEXIT_RUNTIME=1 -sEXPORTED_FUNCTIONS=_main \
    -DC4_BOARD_WIDTH="$w" -DC4_BOARD_HEIGHT="$h" \
    -DC4_NUM_THREADS=1 -DC4_NUM_TABLE_ENTRIES=8388617ULL -DC4_ODD_HEIGHT_PAIRING \
    -DC4_CAPPED_PAIRING "$@" src/solver/*.cpp src/solver/parallel/*.cpp src/solver/util/*.cpp \
    research/storage/probe.cpp research/storage/identity.cpp -o "$dir/storage_probe.js"
