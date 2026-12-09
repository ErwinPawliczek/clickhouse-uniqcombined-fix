#!/bin/bash
# Many-groups GROUP BY and finalization-only timings. Usage: groupby.sh <clickhouse binary> <label>
# Prints label,query,best-of-5 seconds
B=$1; L=$2
run() { # name, setup, query
  local best=999
  for i in 1 2 3 4 5; do
    t=$($B local --max_threads 8 --time -n -q "$2 $3" 2>&1 >/dev/null | tail -1)
    best=$(python3 -c "print(min($best, $t))")
  done
  echo "$L,$1,$best"
}
# full aggregation: 20k groups x 50k distinct (K=17, HyperLogLog mode), 1M groups x 1000 distinct (K=12, HyperLogLog mode)
run gb_k17_20k_groups "" "SELECT sum(u) FROM (SELECT number % 20000 AS k, uniqCombined(intHash64(number)) AS u FROM numbers_mt(1000000000) GROUP BY k)"
run gb_k12_1M_groups "" "SELECT sum(u) FROM (SELECT number % 1000000 AS k, uniqCombined(12)(intHash64(number)) AS u FROM numbers_mt(1000000000) GROUP BY k)"
# finalization only: states are built first (not timed: --time reports the last query), then only size() runs per group
run fin_k12_1M_groups "CREATE TABLE t ENGINE = Memory AS SELECT number % 1000000 AS k, uniqCombinedState(12)(intHash64(number)) AS s FROM numbers_mt(1000000000) GROUP BY k;" "SELECT sum(finalizeAggregation(s)) FROM t"
run fin_k17_20k_groups "CREATE TABLE t ENGINE = Memory AS SELECT number % 20000 AS k, uniqCombinedState(intHash64(number)) AS s FROM numbers_mt(1000000000) GROUP BY k;" "SELECT sum(finalizeAggregation(s)) FROM t"
