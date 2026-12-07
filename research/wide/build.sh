#!/bin/sh
set -eu
w=$1 h=$2 mode=$3
case $mode in
    base) flags="" ;;
    on) flags=-DC4_LOCAL_REPLY ;;
    profile) flags="-DC4_LOCAL_REPLY -DC4_REPLY_COUNTS" ;;
    four) flags=-DC4_FOUR_REPLY ;;
    *) exit 2 ;;
esac
mkdir -p out/wide
g++ -std=c++20 -O3 -DNDEBUG -pthread -Wall -DC4_BOARD_WIDTH="$w" -DC4_BOARD_HEIGHT="$h" \
    -DC4_NUM_THREADS=1 -DC4_NUM_TABLE_ENTRIES=262147ULL -DC4_ODD_HEIGHT_PAIRING \
    -DC4_CAPPED_PAIRING $flags research/pairing/probe.cpp src/solver/*.cpp \
    src/solver/parallel/*.cpp src/solver/util/*.cpp -o "out/wide/$w-$h-$mode"
