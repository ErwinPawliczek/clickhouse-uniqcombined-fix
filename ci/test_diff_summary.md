Line-by-line check of every stateless test whose output differs between the shipped and patched builds (same number of
lines; every differing line has the same text with only numbers changed):

| test | lines differ | max relative change | non-numeric changes |
|---|---|---|---|
| 00212_long_shard_aggregate_function_uniq | 302 | 0.037% | none (uniqHLL12, ~54k values per group) |
| 01016_uniqCombined64 | 2 | 0.0075% | none |
| 01865_aggregator_overflow_row | 1 | 0.010% | none |
| 04511_uniq_combined_sparse_column | 5 | 0.005% | none |
| 05366_uniq_combined_merge_into_empty | 18 | 0.034% | none |
| 05329_adaptive_aggregator_distinct_payload | 2 | 0 | only the timestamps in the test's own diff header (fails on both builds) |
