#!/bin/bash
# Builds two harness binaries from the real ClickHouse header: h_shipped (master) and h_patched (master + our patch).
# Only I/O and exception headers are stubbed (shim/). Needs clang++ >= 17 (ClickHouse's base/types.h uses _BitInt).
set -euo pipefail
cd "$(dirname "$0")"
BASE=${BASE:-f61dbeefb5a78a42fd5dfc4fa55d04a0a2ab1730}
if [ ! -d chsrc ]; then
  git init -q chsrc
  git -C chsrc fetch -q --depth 1 --filter=blob:none https://github.com/ClickHouse/ClickHouse.git "$BASE"
  git -C chsrc sparse-checkout set --no-cone src/Common/HyperLogLogCounter.h src/Common/CompactArray.h \
    src/Common/HyperLogLogBiasEstimator.h base/base/unaligned.h base/base/sanitizer_defs.h base/base/types.h \
    src/AggregateFunctions/UniqCombinedBiasData.cpp src/AggregateFunctions/UniqCombinedBiasData.h
  git -C chsrc checkout -q FETCH_HEAD
fi
mkdir -p shipped/Common patched/Common
cp chsrc/src/Common/HyperLogLogCounter.h shipped/Common/
cp chsrc/src/Common/HyperLogLogCounter.h patched/Common/
patch -s -d patched -p2 < ../patch/0001-hyperloglog-ertl-estimator.patch
CXX=${CXX:-clang++}
$CXX -std=c++23 -O2 -Ishim -Ishipped -Ichsrc/base -Ichsrc/src -o h_shipped harness.cpp chsrc/src/AggregateFunctions/UniqCombinedBiasData.cpp
$CXX -std=c++23 -O2 -Wall -Wextra -Ishim -Ipatched -Ichsrc/base -Ichsrc/src -o h_patched harness.cpp chsrc/src/AggregateFunctions/UniqCombinedBiasData.cpp
$CXX -std=c++23 -O2 -Wall -Wextra -Ishim -Ipatched -Ichsrc/base -Ichsrc/src -o unit unit.cpp
./unit
for f in ../data/states_k17/*.bin; do echo "$(basename $f) binary=$(cat $f.val) $(./h_shipped 17 $f | cut -d' ' -f2) $(./h_patched 17 $f | cut -d' ' -f2)"; done | awk '{print $1, $2, "shipped="$3, "patched="$4}'
