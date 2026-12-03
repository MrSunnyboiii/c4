#!/bin/sh
set -eu
# Run at repository root; profile and candidate source copies live only under out/.
w=${1:?width} h=${2:?height} t=${3:?workers} arm=${4:?arm}
shift 4
dir="out/order-${w}x${h}-$t-$arm"
"${CMAKE:-cmake}" -S research/ordering -B "$dir" -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_CXX_FLAGS_RELEASE="-O3 -DNDEBUG" -DCMAKE_UNITY_BUILD=ON \
    -DCMAKE_UNITY_BUILD_BATCH_SIZE=20 -DBOARD_WIDTH="$w" -DBOARD_HEIGHT="$h" \
    -DNUM_THREADS="$t" -DARM="$arm" -DODD_HEIGHT_PAIRING=OFF -DCAPPED_PAIRING=OFF \
    -DHORIZON_WINDOWS=OFF
"${CMAKE:-cmake}" --build "$dir" --parallel "${BUILD_JOBS:-2}" --target "${@:-probe}"
