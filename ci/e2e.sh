#!/bin/bash
# End-to-end SQL on one clickhouse binary (clickhouse local). Usage: e2e.sh <binary> <label> >> results
# Prints CSV lines: label,test,param,value
set -u; B=$1; L=$2; Q() { $B local --max_threads 8 -q "$1"; }
if [ -z "${SKIP_SCANS:-}" ]; then
# 1. full scans, seed 0, same keys as data/results_big30.csv
for n in 1000000000 3000000000 10000000000 20000000000 50000000000 100000000000; do
  v=$(Q "SELECT uniqCombined(intHash64(number)) FROM numbers_mt($n)"); echo "$L,scan_k17,$n,$v"
done
for K in 12 20; do for n in 1000000000 20000000000 50000000000; do
  v=$(Q "SELECT uniqCombined($K)(intHash64(number)) FROM numbers_mt($n)"); echo "$L,scan_k$K,$n,$v"; done; done
v=$(Q "SELECT uniqCombined64(intHash64(number)) FROM numbers_mt(20000000000)"); echo "$L,scan_uc64,20000000000,$v"
v=$(Q "SELECT uniqHLL12(intHash64(number)) FROM numbers_mt(1000000000)"); echo "$L,scan_hll12,1000000000,$v"
fi
# 2. merge order: 20B keys split into 10 parts of different sizes (incl. tiny parts in array / hash-set mode), merged in
#    several orders and as a tree, vs one pass over all keys
T=$(mktemp -d); 
Q "SELECT toUInt64(number % 10) AS p, uniqCombinedState(intHash64(number)) AS s FROM numbers_mt(20000000000) GROUP BY p
   UNION ALL SELECT toUInt64(10 + number % 3) AS p, uniqCombinedState(intHash64(number)) FROM numbers_mt(100) GROUP BY p
   UNION ALL SELECT toUInt64(13), uniqCombinedState(intHash64(number)) FROM numbers_mt(5000)
   INTO OUTFILE '$T/parts.bin' FORMAT RowBinary"
S="file('$T/parts.bin', RowBinary, 'p UInt64, s AggregateFunction(uniqCombined, UInt64)')"
echo "$L,merge_all,asc,$(Q "SELECT uniqCombinedMerge(s) FROM (SELECT * FROM $S ORDER BY p)")"
echo "$L,merge_all,desc,$(Q "SELECT uniqCombinedMerge(s) FROM (SELECT * FROM $S ORDER BY p DESC) SETTINGS max_threads=1")"
echo "$L,merge_all,random,$(Q "SELECT uniqCombinedMerge(s) FROM (SELECT * FROM $S ORDER BY rand()) SETTINGS max_threads=1")"
echo "$L,merge_all,tree,$(Q "SELECT uniqCombinedMerge(x) FROM (SELECT uniqCombinedMergeState(s) x FROM $S WHERE p % 2 = 0 UNION ALL SELECT uniqCombinedMergeState(s) FROM $S WHERE p % 2 = 1)")"
echo "$L,merge_small_first,arrayReduce,$(Q "SELECT arrayReduce('uniqCombinedMerge', groupArray(s)) FROM (SELECT * FROM $S ORDER BY p DESC)")"
echo "$L,single_pass,20B,$(Q "SELECT uniqCombined(intHash64(number)) FROM numbers_mt(20000000000)")"
# 3. empty state, tiny sets, K=12 corners (exact below the HLL switch, around the switch at 2^(K-4)=256 hashes and 2.5m)
echo "$L,empty,-,$(Q "SELECT uniqCombined(x) FROM (SELECT toUInt64(1) x WHERE 0)")"
echo "$L,empty_merge,-,$(Q "SELECT uniqCombinedMerge(s) FROM (SELECT uniqCombinedState(toUInt64(1)) s WHERE 0)")"
for n in 0 1 2 16 255 256 257 1000 4095 4096 10240 20000 100000; do
  echo "$L,k12,$n,$(Q "SELECT uniqCombined(12)(number) FROM numbers($n)")"; done
# 4. reading old (23.8.16.40) states: file name = function_K_type_n.bin, RowBinary
for f in /workspace/research/chold/states/*.bin; do
  IFS=_ read fn K ty n <<< "$(basename $f .bin)"
  echo "$L,old_state,$(basename $f .bin),$(Q "SELECT finalizeAggregation(s) FROM file('$f', RowBinary, 's AggregateFunction($fn($K), $ty)')")"; done
rm -rf $T
