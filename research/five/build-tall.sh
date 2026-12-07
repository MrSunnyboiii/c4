#!/bin/sh
# Standalone supplementary solves; not the matched performance builds.
set -eu
h=$1
case "$h" in
    9|10|11) entries=262147 ;;
    12) entries=524309 ;;
    13) entries=16777259 ;;
    *) exit 2 ;;
esac
entry=research/pairing/probe.cpp
exe=out/wide/5-$h-base
case "${2:-base}" in
    base) ;;
    lower) entries=4194319; entry=research/five/lower.cpp; exe=out/five/lower-$h ;;
    large) entries=16777259; exe=out/five/large-$h ;;
    *) exit 2 ;;
esac
mkdir -p out/five out/wide
g++ -std=c++20 -O3 -DNDEBUG -pthread -Wall -DC4_ODD_HEIGHT_PAIRING -DC4_CAPPED_PAIRING \
    -DC4_BOARD_WIDTH=5 -DC4_BOARD_HEIGHT="$h" -DC4_NUM_THREADS=1 \
    -DC4_NUM_TABLE_ENTRIES="${entries}ULL" "$entry" src/solver/*.cpp \
    src/solver/parallel/*.cpp src/solver/util/*.cpp -o "$exe"
