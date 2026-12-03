#!/bin/sh
# Run from repository root; the CMake mode controls extra flags, Release supplies -O3 -DNDEBUG.
set -eu
w=${1:?width} h=${2:?height} threads=${3:?threads} mode=${4:?off/on/profile/cap/cap-profile}
entries=${5:-4194319}
cap=OFF
single=OFF; gate=OFF; depth=0
case "$mode" in
    off) enabled=OFF; profile=OFF ;;
    on) enabled=ON; profile=OFF ;;
    profile) enabled=ON; profile=ON ;;
    cap) enabled=ON; profile=OFF; cap=ON ;;
    cap-profile) enabled=ON; profile=ON; cap=ON ;;
    single|single-profile|single-window|single-window-profile|single-deep|single-nocap)
        enabled=ON; cap=ON; single=ON; profile=OFF
        case "$mode" in *-profile) profile=ON;; esac
        case "$mode" in *window*|*deep*) gate=ON;; esac
        if [ "$mode" = single-nocap ]; then gate=ON; cap=OFF; fi
        case "$mode" in *deep*) depth=16;; esac ;;
    *) echo "unknown pairing experiment: $mode" >&2; exit 2 ;;
esac
dir="out/pair-$w-$h-$threads-$mode-$entries"
cmake -S . -B "$dir" -DCMAKE_BUILD_TYPE=Release -DMODE=DEBUG \
    -DBOARD_WIDTH="$w" -DBOARD_HEIGHT="$h" -DNUM_THREADS="$threads" \
    -DNUM_TABLE_ENTRIES="$entries" -DODD_HEIGHT_PAIRING="$enabled" -DPROFILE_PAIRING="$profile" \
    -DCAPPED_PAIRING="$cap" -DSINGLETON_PAIRING="$single" -DSINGLETON_WINDOW_GATE="$gate" \
    -DSINGLETON_MIN_HOLES="$depth"
cmake --build "$dir" --target pairing_probe test -j "${BUILD_JOBS:-2}"
