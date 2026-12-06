#!/bin/sh
# GNU/Linux, from repository root. Match CMake Release, MODE=DEBUG (-O3 -DNDEBUG).
set -eu
h=${1:?height} mode=${2:?base/on/profile}
flags=
case "$mode" in
    base) ;;
    on) flags=-DC4_FOUR_REPLY ;;
    profile) flags="-DC4_PROFILE_PAIRING research/four/trace.cpp -Wl,--wrap=_ZNK8Position4hashERb" ;;
    *) exit 2 ;;
esac
mkdir -p out/four
g++ -std=c++20 -O3 -DNDEBUG -pthread -Wall -DC4_BOARD_WIDTH=4 -DC4_BOARD_HEIGHT="$h" \
    -DC4_NUM_THREADS=1 -DC4_NUM_TABLE_ENTRIES=262147ULL -DC4_ODD_HEIGHT_PAIRING \
    -DC4_CAPPED_PAIRING $flags research/pairing/probe.cpp src/solver/*.cpp \
    src/solver/parallel/*.cpp src/solver/util/*.cpp -o "out/four/$h-$mode"
