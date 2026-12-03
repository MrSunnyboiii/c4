#!/bin/sh
# Run from repository root; the common benchmark checks score, move and child value.
set -eu
for spec in '4555e02 original' '3d4c020 pop' 'ddc5f82 odd' 'ae8c91b combined' 'ae8c91b capped'; do
    set -- $spec; dir="out/single-hist-$2"
    mkdir -p "$dir"
    git archive "$1" src/solver -o "$dir/solver.tar"
    git archive ae8c91b scripts/benchmark.cpp -o "$dir/bench.tar"
    tar -xf "$dir/solver.tar" -C "$dir"
    tar -xf "$dir/bench.tar" -C "$dir"
    flags=''
    case "$2" in odd|combined) flags=-DC4_ODD_HEIGHT_PAIRING;;
        capped) flags='-DC4_ODD_HEIGHT_PAIRING -DC4_CAPPED_PAIRING';; esac
    "${CXX:-c++}" -std=c++20 -O3 -DNDEBUG -pthread -DC4_BOARD_WIDTH=7 -DC4_BOARD_HEIGHT=5 \
        -DC4_NUM_THREADS=1 -DC4_NUM_TABLE_ENTRIES=8388617ULL $flags "$dir"/src/solver/*.cpp \
        "$dir"/src/solver/*/*.cpp "$dir/scripts/benchmark.cpp" -o "$dir/benchmark"
done
for i in 0 1 2 3 4 5; do
    if [ "$((i % 2))" = 0 ]; then set -- original pop odd combined capped
    else set -- capped combined odd pop original; fi
    for arm do
        echo "$i $arm"
        "out/single-hist-$arm/benchmark" '' 0
    done
done
