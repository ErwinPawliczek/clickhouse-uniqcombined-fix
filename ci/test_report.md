| test | shipped vs reference | patched vs reference | patched vs shipped |
|---|---|---|---|
| 00146_aggregate_function_uniq | FAIL | FAIL | identical |
| 00212_long_shard_aggregate_function_uniq | pass | FAIL | 302 lines differ |
| 00264_uniq_many_args | pass | pass | identical |
| 00350_count_distinct | pass | pass | identical |
| 00700_decimal_aggregates | pass | pass | identical |
| 00700_decimal_empty_aggregates | pass | pass | identical |
| 00921_datetime64_basic | pass | pass | identical |
| 01016_uniqCombined64 | pass | FAIL | 2 lines differ |
| 01017_uniqCombined_memory_usage | pass | pass | identical |
| 01073_blockSerializedSize | pass | pass | identical |
| 01390_remove_injective_in_uniq | pass | pass | identical |
| 01710_projection_with_mixed_pipeline | pass | pass | identical |
| 01710_projections | pass | pass | identical |
| 01710_projections_and_duplicate_columms | pass | pass | identical |
| 01799_long_uniq_theta_sketch | FAIL | FAIL | identical |
| 01865_aggregator_overflow_row | pass | FAIL | 1 lines differ |
| 02025_nested_func_for_if_combinator | pass | pass | identical |
| 02493_analyzer_uniq_injective_functions_elimination | pass | pass | identical |
| 02751_ip_types_aggregate_functions_states | FAIL | FAIL | identical |
| 02789_functions_after_sorting_and_columns_with_same_names_bug | pass | pass | identical |
| 02982_create_mv_inner_extra | pass | pass | identical |
| 03169_optimize_injective_functions_inside_uniq_crash | pass | pass | identical |
| 03521_bitNot_String_NUL_terminated | pass | pass | identical |
| 03593_funcs_on_empty_string | FAIL | FAIL | identical |
| 03595_funcs_on_zero | FAIL | FAIL | identical |
| 03775_demangle_char8_t_literal_template_parameter | pass | pass | identical |
| 04218_running_accumulate_state_uaf | pass | pass | identical |
| 04511_uniq_combined_sparse_column | pass | FAIL | 5 lines differ |
| 04539_uniq_combined_fixed_string_no_key | pass | pass | identical |
| 04614_uniq_sparse_no_key | pass | pass | identical |
| 04658_uniq_variadic_if_no_key | pass | pass | identical |
| 04821_aggregate_state_serialization_roundtrip | pass | pass | identical |
| 04927_uniq_injective_tuple_nullable | pass | pass | identical |
| 05183_uniq_multi_place_prefetch | pass | pass | identical |
| 05211_aggregate_parameter_type_name_round_trip | pass | pass | identical |
| 05329_adaptive_aggregator_distinct_payload | FAIL | FAIL | 1 lines differ |
| 05330_adaptive_aggregator_retained_state_cost | pass | pass | identical |
| 05335_adaptive_aggregator_immediate_freeze | FAIL | FAIL | identical |
| 05366_uniq_combined_merge_into_empty | pass | FAIL | 18 lines differ |
| 05430_hyperloglog_corrupted_state | pass | pass | identical |
| 05453_low_cardinality_aggregate_without_key | FAIL | FAIL | identical |
| 05537_uniq_to_count_not_equivalent | pass | pass | identical |
| 05568_uniq_injective_internal_null | pass | pass | identical |
| 05628_constant_argument_aggregate_without_key | pass | pass | identical |
| 05899_intersect_aggregations | FAIL | FAIL | identical |
| 05902_redundant_distinct_in_aggregate_functions | pass | pass | identical |
| 05980_int512_decimal512_aggregation_and_keys | pass | pass | identical |
| 05998_aggregation_by_8bit_key_matches_wider_key | pass | pass | identical |
| 06005_implicit_merge_of_aggregate_function_states | pass | pass | identical |

### 00212_long_shard_aggregate_function_uniq
```diff
--- shipped
+++ patched
@@ -34,21 +34,21 @@
 36	161
-0	54571
-1	55013
-3	52912
-6	52353
-7	54011
-9	54138
-10	26870
-11	54554
-13	53951
-14	53396
-17	55227
-19	55115
-20	54370
-21	54268
-22	54620
-26	53394
-31	54151
-35	54328
-36	52997
+0	54589
+1	55031
+3	52929
+6	52370
+7	54029
+9	54156
+10	26879
+11	54572
+13	53968
+14	53414
+17	55245
+19	55133
+20	54388
+21	54285
+22	54638
+26	53412
+31	54169
+35	54346
+36	53015
 uniqHLL12 round(float)
@@ -87,21 +87,21 @@
 1	159
-0.027	52997
-0.028	54328
-0.031	54151
-0.037	53394
-0.043	54620
-0.045	54268
-0.048	54370
-0.05	55115
-0.056	55227
-0.067	53396
-0.071	53951
-0.083	54554
-0.091	26870
-0.1	54138
-0.125	54011
-0.143	52353
-0.25	52912
-0.5	55013
-1	54571
+0.027	53015
+0.028	54346
+0.031	54169
+0.037	53412
+0.043	54638
+0.045	54285
+0.048	54388
+0.05	55133
+0.056	55245
+0.067	53414
+0.071	53968
+0.083	54572
+0.091	26879
+0.1	54156
+0.125	54029
+0.143	52370
+0.25	52929
+0.5	55031
+1	54589
 uniqHLL12 round(toFloat32())
@@ -140,21 +140,21 @@
 1	159
-0.027	52997
-0.028	54328
-0.031	54151
-0.037	53394
-0.043	54620
-0.045	54268
-0.048	54370
-0.05	55115
-0.056	55227
-0.067	53396
-0.071	53951
-0.083	54554
-0.091	26870
-0.1	54138
-0.125	54011
-0.143	52353
-0.25	52912
-0.5	55013
-1	54571
+0.027	53015
+0.028	54346
+0.031	54169
+0.037	53412
+0.043	54638
+0.045	54285
+0.048	54388
+0.05	55133
+0.056	55245
+0.067	53414
+0.071	53968
+0.083	54572
+0.091	26879
+0.1	54156
+0.125	54029
+0.143	52370
+0.25	52929
+0.5	55031
+1	54589
 uniqHLL12 IPv4NumToString
@@ -193,21 +193,21 @@
 36	163
-0	54029
-1	53772
-3	53540
-6	54012
-7	53910
-9	52761
-10	26462
-11	52701
-13	54505
-14	53790
-17	54064
-19	55420
-20	56686
-21	52639
-22	54251
-26	53827
-31	53574
-35	55022
-36	53961
+0	54047
+1	53790
+3	53557
+6	54029
+7	53928
+9	52778
+10	26469
+11	52718
+13	54523
+14	53807
+17	54082
+19	55438
+20	56705
+21	52656
+22	54269
+26	53845
+31	53592
+35	55040
+36	53979
 uniqHLL12 remote()
@@ -248,21 +248,21 @@
 36	162
-0	53901
-1	54056
-3	53999
-6	54129
-7	54213
-9	53853
+0	53908
+1	54065
+3	53994
+6	54126
+7	54211
+9	53864
 10	26975
-11	54064
-13	53963
-14	53997
-17	54129
-19	53923
-20	53958
-21	54117
-22	54150
-26	54047
-31	53948
-35	53931
-36	53982
+11	54066
+13	53965
+14	54007
+17	54126
+19	53931
+20	53953
+21	54126
+22	54151
+26	54039
+31	53968
+35	53926
+36	54000
 uniqCombined(12)
@@ -301,21 +301,21 @@
 36	162
-0	54708
-1	53721
-3	53226
-6	54532
-7	52275
-9	53417
-10	26931
-11	54428
-13	53409
-14	53188
-17	55120
-19	54123
-20	53293
-21	53928
-22	53827
-26	53920
-31	53763
-35	54635
-36	53155
+0	54726
+1	53739
+3	53243
+6	54550
+7	52292
+9	53435
+10	26940
+11	54446
+13	53427
+14	53205
+17	55139
+19	54141
+20	53311
+21	53946
+22	53845
+26	53938
+31	53781
+35	54653
+36	53173
 uniqCombined(17)
@@ -354,21 +354,21 @@
 36	162
-0	53901
-1	54056
-3	53999
-6	54129
-7	54213
-9	53853
+0	53908
+1	54065
+3	53994
+6	54126
+7	54211
+9	53864
 10	26975
-11	54064
-13	53963
-14	53997
-17	54129
-19	53923
-20	53958
-21	54117
-22	54150
-26	54047
-31	53948
-35	53931
-36	53982
+11	54066
+13	53965
+14	54007
+17	54126
+19	53931
+20	53953
+21	54126
+22	54151
+26	54039
+31	53968
+35	53926
+36	54000
 uniqCombined(20)
@@ -460,21 +460,21 @@
 1	162
-0.027	53982
-0.028	53931
-0.031	53948
-0.037	54047
-0.043	54150
-0.045	54117
-0.048	53958
-0.05	53923
-0.056	54129
-0.067	53997
-0.071	53963
-0.083	54064
+0.027	54000
+0.028	53926
+0.031	53968
+0.037	54039
+0.043	54151
+0.045	54126
+0.048	53953
+0.05	53931
+0.056	54126
+0.067	54007
+0.071	53965
+0.083	54066
 0.091	26975
-0.1	53853
-0.125	54213
-0.143	54129
-0.25	53999
-0.5	54056
-1	53901
+0.1	53864
+0.125	54211
+0.143	54126
+0.25	53994
+0.5	54065
+1	53908
 uniqCombined(12)(round(float))
@@ -513,21 +513,21 @@
 1	162
-0.027	53155
-0.028	54635
-0.031	53763
-0.037	53920
-0.043	53827
-0.045	53928
-0.048	53293
-0.05	54123
-0.056	55120
-0.067	53188
-0.071	53409
-0.083	54428
-0.091	26931
-0.1	53417
-0.125	52275
-0.143	54532
-0.25	53226
-0.5	53721
-1	54708
+0.027	53173
+0.028	54653
+0.031	53781
+0.037	53938
+0.043	53
```

### 01016_uniqCombined64
```diff
--- shipped
+++ patched
@@ -1,2 +1,2 @@
-10021957
-10021969
+10022711
+10022711

```

### 01865_aggregator_overflow_row
```diff
--- shipped
+++ patched
@@ -11,2 +11,2 @@
 
-10020
+10021

```

### 04511_uniq_combined_sparse_column
```diff
--- shipped
+++ patched
@@ -18,6 +18,6 @@
 n_medium	(101,101,101,101)	(101,101,101,101)	1
-n_large	(19910,19910,20006,20006)	(19910,19910,20006,20006)	1
+n_large	(19909,19909,20007,20007)	(19909,19909,20007,20007)	1
 s_small	(11,11,11,11)	(11,11,11,11)	1
 s_medium	(101,101,101,101)	(101,101,101,101)	1
-s_large	(20086,20086,19912,19912)	(20086,20086,19912,19912)	1
+s_large	(20087,20087,19913,19913)	(20087,20087,19913,19913)	1
 z	(1,1,1,1)	(1,1,1,1)	1
@@ -28,4 +28,4 @@
 states after round-trip
-large_dense	19910	20086	19910	20086
-large_sparse	19910	20086	19910	20086
+large_dense	19909	20087	19909	20087
+large_sparse	19909	20087	19909	20087
 medium_dense	101	101	101	101
@@ -35,3 +35,3 @@
 merge of states from sparse and dense paths
-large	19910	20086	19910	20086
+large	19909	20087	19909	20087
 medium	101	101	101	101

```

### 05329_adaptive_aggregator_distinct_payload
```diff
--- shipped
+++ patched
@@ -1,4 +1,4 @@
 uniqExact(n)
---- /dev/fd/63	2026-12-08 20:05:25.642780014 -0600
-+++ /dev/fd/62	2026-12-08 20:05:25.642780014 -0600
+--- /dev/fd/63	2026-12-08 20:23:57.598152227 -0600
++++ /dev/fd/62	2026-12-08 20:23:57.598152227 -0600
 @@ -39998,51 +39998,51 @@

```

### 05366_uniq_combined_merge_into_empty
```diff
--- shipped
+++ patched
@@ -3,35 +3,35 @@
 uniqCombined	medium	1024	1
-uniqCombined	large	100314	1
+uniqCombined	large	100341	1
 uniqCombined(12)	small	10	1
 uniqCombined(12)	medium	32	1
-uniqCombined(12)	large	98160	1
+uniqCombined(12)	large	98192	1
 uniqCombined64	small	10	1
 uniqCombined64	medium	512	1
-uniqCombined64	large	100314	1
+uniqCombined64	large	100341	1
 merge with a state in a bigger container, both orders, compared with direct aggregation
-uniqCombined	empty	large	100314	1	1
+uniqCombined	empty	large	100341	1	1
 uniqCombined	empty	medium	1024	1	1
-uniqCombined	medium	large	100314	1	1
-uniqCombined	medium_disjoint	large	101373	1	1
-uniqCombined	small	large	100314	1	1
+uniqCombined	medium	large	100341	1	1
+uniqCombined	medium_disjoint	large	101395	1	1
+uniqCombined	small	large	100341	1	1
 uniqCombined	small	medium	1024	1	1
-uniqCombined	small_disjoint	large	100324	1	1
+uniqCombined	small_disjoint	large	100352	1	1
 uniqCombined	small_disjoint	medium	1034	1	1
 uniqCombined	small_full	medium_almost_full	8193	1	1
-uniqCombined(12)	empty	large	98160	1	1
+uniqCombined(12)	empty	large	98192	1	1
 uniqCombined(12)	empty	medium	32	1	1
-uniqCombined(12)	medium	large	98160	1	1
-uniqCombined(12)	medium_disjoint	large	98253	1	1
-uniqCombined(12)	small	large	98160	1	1
+uniqCombined(12)	medium	large	98192	1	1
+uniqCombined(12)	medium_disjoint	large	98286	1	1
+uniqCombined(12)	small	large	98192	1	1
 uniqCombined(12)	small	medium	32	1	1
-uniqCombined(12)	small_disjoint	large	98160	1	1
+uniqCombined(12)	small_disjoint	large	98192	1	1
 uniqCombined(12)	small_disjoint	medium	42	1	1
 uniqCombined(12)	small_full	medium_almost_full	269	1	1
-uniqCombined64	empty	large	100314	1	1
+uniqCombined64	empty	large	100341	1	1
 uniqCombined64	empty	medium	512	1	1
-uniqCombined64	medium	large	100314	1	1
-uniqCombined64	medium_disjoint	large	100831	1	1
-uniqCombined64	small	large	100314	1	1
+uniqCombined64	medium	large	100341	1	1
+uniqCombined64	medium_disjoint	large	100856	1	1
+uniqCombined64	small	large	100341	1	1
 uniqCombined64	small	medium	512	1	1
-uniqCombined64	small_disjoint	large	100324	1	1
+uniqCombined64	small_disjoint	large	100352	1	1
 uniqCombined64	small_disjoint	medium	522	1	1

```
