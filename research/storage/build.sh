#!/bin/sh
set -eu
w=${1:?width} h=${2:?height} m=${3:?entries} arm=${4:?OFF/ON/defer/shallow}
dir="out/storage-$w-$h-$m-$arm"
case "$arm" in
    OFF) flag="" ;;
    ON) flag=C4_LOCAL_TABLE_TIER; src=table ;;
    defer) flag=C4_DEFER_TABLE_KEY; src=search ;;
    shallow) flag=C4_SKIP_SHALLOW_TT; src=search ;;
    *) exit 2 ;;
esac
if [ -n "$flag" ] && ! grep -q "$flag" "src/solver/$src.cpp"; then
    echo "Apply the experiment patch in a separate worktree first (see README)." >&2
    exit 1
fi
cmake -S . -B "$dir" -DCMAKE_BUILD_TYPE=Release -DMODE=DEBUG \
    -DNUM_THREADS=1 -DBOARD_WIDTH="$w" -DBOARD_HEIGHT="$h" -DNUM_TABLE_ENTRIES="$m" \
    -DODD_HEIGHT_PAIRING=ON -DCAPPED_PAIRING=ON "-DCMAKE_CXX_FLAGS=${flag:+-D$flag}"
cmake --build "$dir" -j "${BUILD_JOBS:-2}" --target storage_probe pairing_probe test
