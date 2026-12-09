#!/bin/bash
# Many-groups GROUP BY and finalization-only timings, sized for a 15 GB box (per-thread states: threads x groups x state size).
# Usage: groupby.sh <clickhouse binary> <label>. Prints label,query,best-of-3 seconds,result
B=$1; L=$2
run() { # name, setup, query
  local best=999 res
  for i in 1 2 3; do
    out=$($B local --max_threads 8 --max_memory_usage 6000000000 --time -n -q "$2 $3" 2>/tmp/gb_err.$$) || { echo "$L,$1,ERROR,$(head -c 200 /tmp/gb_err.$$)"; return; }
    t=$(tail -1 /tmp/gb_err.$$); res=$out
    best=$(python3 -c "print(min($best, float('$t')))")
  done
  echo "$L,$1,$best,$res"
}
# 2,000 groups x 500k distinct (K=17, HyperLogLog mode, saturated registers present -> tau runs): ~1.3 GB of states
run gb_k17_2k_groups "" "SELECT sum(u) FROM (SELECT number % 2000 AS k, uniqCombined(intHash64(number)) AS u FROM numbers_mt(1000000000) GROUP BY k)"
# 100,000 groups x 10k distinct (K=12, HyperLogLog mode): ~2 GB of states
run gb_k12_100k_groups "" "SELECT sum(u) FROM (SELECT number % 100000 AS k, uniqCombined(12)(intHash64(number)) AS u FROM numbers_mt(1000000000) GROUP BY k)"
# finalization only (states built first in the same session; --time reports the last query only)
run fin_k12_100k_groups "DROP TABLE IF EXISTS t; CREATE TABLE t ENGINE = Memory AS SELECT number % 100000 AS k, uniqCombinedState(12)(intHash64(number)) AS s FROM numbers_mt(1000000000) GROUP BY k;" "SELECT sum(finalizeAggregation(s)) FROM t"
run fin_k17_2k_groups "DROP TABLE IF EXISTS t; CREATE TABLE t ENGINE = Memory AS SELECT number % 2000 AS k, uniqCombinedState(intHash64(number)) AS s FROM numbers_mt(1000000000) GROUP BY k;" "SELECT sum(finalizeAggregation(s)) FROM t"
