# ClickHouse `uniqCombined`: a drop-in estimator fix for 32-bit states

`uniqCombined` is ClickHouse's recommended approximate count-distinct function (HyperLogLog-based). For numeric arguments, tuples and multiple
arguments it uses a 32-bit hash, and its final estimate is the classic HyperLogLog formula plus hand-made corrections.
Two things go wrong:

1. **Above about 1B distinct values it undercounts, then collapses**: −1.2% at 1B, −8.9% at 3B, −45% at 10B, −69% at 20B
   (30 runs each, real ClickHouse states; open issue [#63066](https://github.com/ClickHouse/ClickHouse/issues/63066)).
2. **For any precision K other than the default 17 there is a +2.4% jump** at n = 2.5·2^K, where the code switches
   from LinearCounting to raw HyperLogLog. Only K=17 has an empirical bias table.

Replacing only the final formula with **Otmar Ertl's improved estimator** (2017, [arXiv:1702.01284](https://arxiv.org/abs/1702.01284),
section 4; used by Redis since 2018) fixes both from the same registers. The stored state format does not change, so
existing states in tables and materialized views give the corrected answer once the code is updated.

**Credit:** the estimator is Ertl's, not ours. This repo adds evidence on real ClickHouse states, a full ClickHouse
build with the patch, and the patch itself. Ertl's estimator was proposed for ClickHouse in
[#2073](https://github.com/ClickHouse/ClickHouse/issues/2073) (2018), where the open question was "Is there any evidence
that the proposed implementations going to be better than the `uniqCombined` function?". This is meant as that evidence.

![fig1](figures/fig1_uniqcombined_large_n.png)

## Threats to validity (read first)

- **Not a fix past ~25B for 32-bit states.** A 32-bit hash with K=17 caps every register at rank 16. Past roughly
  2·10^10 most registers are at the cap and there is little information left: patched RMS error is 0.59% (simulation)
  / 0.69% (real, 30 runs) at 2·10^10, about 2× 1.04/√m at 1.5–2·10^10 for every K, 5% at 4.6·10^10 (K=17) and 34% at
  5.4·10^10 (K=12). When **every** register is at the cap (about 37B values for K=12, 46B for K=17, 65B for K=20) the
  state only bounds the count from below; the patch then returns a finite lower bound (about 2^32·ln m: 50.6B for
  K=17, 35.7B for K=12) instead of infinity. The shipped code returns about 6.2B there. `uniqCombined64` remains the right choice for
  very large sets.
- **"Within 1%" is not true for every run at 20B.** At 1B–10B every one of 30 real runs is within 0.7% (1,000 simulated
  runs per point: 99th percentile 0.74–0.88%, 0–0.3% of runs off by more than 1%, worst 1.28%). At 20B the worst real
  run is −1.43% and 9% of simulated runs are off by more than 1% (worst 2.1%).
- **Every HyperLogLog-mode answer changes slightly**, also for 64-bit states: +0.007% at 1M (α_m vs α_∞), about
  +0.02% at 1e8 for 32-bit states. `uniqCombined64`, String arguments and `uniqHLL12` (same class) change too, and so do
  ClickHouse's internal users of `HyperLogLogCounter` (DiskSet block filters, adaptive aggregation distinct-key
  counter). 5 stateless test references need updating (below).
- **`size()` is slower** (≈ 8 ns → ≈ 140 ns on a large K=17 state; the τ series needs ~13–22 dependent square roots when
  some register is at the cap). In many-groups GROUP BY and finalization benchmarks the difference is within noise
  (Performance).
- **01016_uniqCombined64** says it exists "to ensure that the result is different" between `uniqCombined` and
  `uniqCombined64` at 1e7. With the patch both give 10022711 (they share all registers there except the few above rank
  16), so that test's intent needs rewording, not just a new reference.
- The full ClickHouse build here is `ENABLE_LIBRARIES=0` (no theta sketches, BLAKE3, h3, …), so 9 of the 49 tests fail
  on shipped and patched alike for environment reasons; they were compared shipped vs patched only. The patch has not
  been through ClickHouse CI.

## The code today

`src/Common/HyperLogLogCounter.h` ([master @ f61dbee](https://github.com/ClickHouse/ClickHouse/blob/f61dbeefb5a78a42fd5dfc4fa55d04a0a2ab1730/src/Common/HyperLogLogCounter.h#L705-L783)):

```cpp
double raw_estimate = alpha_m * bucket_count * bucket_count / denominator.get();
...
if (raw_estimate > (pow2_32 / 30.0))
    fixed_estimate = raw_estimate;                        // no correction above 2^32/30
else
    fixed_estimate = applyCorrection(raw_estimate);        // LinearCounting below 2.5m, or the K=17 bias table
```

With a 32-bit hash and K=17, each register holds at most rank 32 − 17 + 1 = 16. The raw formula assumes registers are
unbounded. By 1B distinct values about 21% of registers sit at the cap, by 10B about 90% (fig 3), and the raw formula
undercounts more and more.

![fig3](figures/fig3_mechanism_register_cap.png)

## The fix

`patch/0001-hyperloglog-ertl-estimator.patch` (one file, +86 −31, applies to master f61dbee). For
`HyperLogLogMode::FullFeatured`, `size()` returns Ertl's estimator, computed from the histogram of register values
C_0..C_(q+1), with q = hash bits − K:

```
z = m·τ(1 − C_(q+1)/m);  for k = q..1: z = (z + C_k)/2;  z += m·σ(C_0/m);  estimate = m² / (2 ln 2 · z)
σ(x) = x + Σ_k≥1 x^(2^k)·2^(k−1)                 (empty registers: replaces LinearCounting and the bias table)
τ(x) = (1 − x − Σ_k≥1 (1 − x^(2^−k))²·2^−k)/3     (registers at the cap: replaces the missing large-range correction)
```

- No empirical constants, table or thresholds. The order of operations is the reference implementation's and Redis's.
- For K ≥ 12 (all `uniqCombined` precisions) the histogram is already kept in the state (`Denominator::rank_count`), so
  `size()` stays O(max_rank). For the compact denominator the registers are scanned once.
- All registers at the cap: one register is counted one rank lower, which gives a finite lower bound.
- Rank counts that do not add up to the number of buckets throw `INCORRECT_DATA` (keeps the corrupted-state check of
  `05430_hyperloglog_corrupted_state`, which the first version of the patch turned into a silent 0).
- Serialization, insert and merge are untouched. Other modes (Raw, LinearCounting, BiasCorrected) are untouched.

## How it was verified

1. **Full ClickHouse build.** master f61dbee built with clang-22 (Release, `ENABLE_LIBRARIES=0`), once shipped and
   once patched. The shipped build returns exactly what the official 26.12.1.2132 binary returns on every end-to-end
   query below.
2. **Real states + real header.** The official binary exported `uniqCombined(K)(x)` and `uniqCombinedState(K)(x)` for
   `x = intHash64(number + seed·10^11)`. `harness/` compiles the real `HyperLogLogCounter.h` shipped and patched
   (only I/O and exception headers stubbed) and calls `size()` on each state. On 2,337 states (K=12..20, 1M..20B, all
   input types) the shipped harness returns exactly what the binary returned; on 2,200 of them the patched harness returns
   exactly what the patched build returns (`ci/results/patched_build_vs_harness.txt`).
3. **Cross-check against independent implementations.** On 2,200 real states the patched estimate is bit-identical
   to Ertl's reference code (`ImprovedRawEstimator`, on-demand and precalculated, copied verbatim into `xcheck/`) and
   to Redis's `hllSigma`/`hllTau` formula, and the rounded result equals Redis's `llroundl` in every case (max
   relative difference 0).
4. **Register-level simulation** (`sim/hll_sim.py`): exact model of 32-bit hashes, bucket choice and the rank cap;
   matches the real states (shipped bias within 0.01 points at 1B..20B, patched RMS 0.285/0.287/0.317/0.349/0.591%
   vs real 0.276/0.325/0.333/0.346/0.693%).
5. **Unit tests** (`harness/unit.cpp`): estimate identical from stored rank counts and from a register scan, after
   merges, 0 for an empty counter, finite lower bound for an all-saturated counter.

## Results

**K = 17 (default), real ClickHouse states, 30 runs per n** (error in %, 95% CI from the t distribution):

| distinct values | runs | shipped mean [95% CI] | shipped RMS | patched mean [95% CI] | patched RMS | patched min..max |
|---|---|---|---|---|---|---|
| 1,000,000,000 | 30 | -1.18% [-1.28, -1.08] | 1.21% | +0.003% [-0.102, +0.107] | 0.276% | -0.55..+0.58 |
| 3,000,000,000 | 30 | -8.88% [-8.98, -8.79] | 8.88% | +0.013% [-0.111, +0.136] | 0.325% | -0.64..+0.69 |
| 6,000,000,000 | 30 | -25.42% [-25.48, -25.37] | 25.42% | +0.012% [-0.115, +0.138] | 0.333% | -0.53..+0.68 |
| 10,000,000,000 | 30 | -44.52% [-44.54, -44.49] | 44.52% | +0.037% [-0.094, +0.168] | 0.346% | -0.54..+0.68 |
| 20,000,000,000 | 30 | -69.32% [-69.32, -69.32] | 69.32% | -0.109% [-0.369, +0.151] | 0.693% | -1.43..+1.00 |

**Simulation, K = 17, 1,000 runs per n:**

simulation, K=17, 1000 runs per point:
| n | shipped mean | patched mean | patched RMS | patched 99th pct of abs error | share of runs off by >1% | worst run |
|---|---|---|---|---|---|---|
| 1,000,000,000 | -1.19% | -0.003% | 0.285% | 0.74% | 0.0% | 0.86% |
| 3,000,000,000 | -8.89% | +0.005% | 0.287% | 0.72% | 0.1% | 1.19% |
| 6,000,000,000 | -25.43% | +0.005% | 0.317% | 0.82% | 0.3% | 1.06% |
| 10,000,000,000 | -44.52% | +0.002% | 0.349% | 0.88% | 0.2% | 1.28% |
| 20,000,000,000 | -69.32% | -0.004% | 0.591% | 1.59% | 9.0% | 2.10% |

**K = 12..20, n from the HyperLogLog switch to 2^40 (simulation, 50–200 runs per point).** Patched RMS relative to
1.04/√m:

sweep (simulation): patched RMS / (1.04/sqrt m), 32-bit hash
| K | 1.04/√m | worst ratio, 2^(K-4) .. 1e10 | ratio at ~2e10 | patched RMS at ~5e10 | shipped worst ratio below 1e9 |
|---|---|---|---|---|---|
| 12 | 1.625% | 1.14 | 1.8 (n=1.8e+10) | 34.2% (n=5.4e+10) | 1.6 |
| 13 | 1.149% | 1.15 | 2.0 (n=2e+10) | 35.2% (n=6e+10) | 2.3 |
| 14 | 0.812% | 1.13 | 2.5 (n=2.3e+10) | 10.2% (n=4.6e+10) | 3.0 |
| 15 | 0.575% | 1.24 | 2.0 (n=1.8e+10) | 13.0% (n=5.1e+10) | 4.3 |
| 16 | 0.406% | 1.13 | 2.2 (n=2.1e+10) | 16.4% (n=5.7e+10) | 6.0 |
| 17 | 0.287% | 1.26 | 1.9 (n=1.8e+10) | 5.4% (n=4.6e+10) | 2.5 |
| 18 | 0.203% | 1.18 | 2.2 (n=2.1e+10) | 3.8% (n=5.2e+10) | 13.1 |
| 19 | 0.144% | 1.27 | 2.1 (n=1.8e+10) | 2.2% (n=4.3e+10) | 17.0 |
| 20 | 0.102% | 1.14 | 1.9 (n=2.1e+10) | 2.7% (n=4.9e+10) | 26.2 |

![fig4](figures/fig4_sweep_k12_20.png)

**K ≠ 17 at the switch point n = 2.5·2^K** (real states; K=17 has the bias table, so no jump):

| K | n = 2.5·2^K | runs | 1.04/√m | shipped bias | shipped RMS | patched bias | patched RMS |
|---|---|---|---|---|---|---|---|
| 12 | 10,240 | 200 | 1.625% | +2.44% | 2.91% | +0.16% | 1.39% |
| 14 | 40,960 | 200 | 0.812% | +2.44% | 2.52% | +0.03% | 0.66% |
| 16 | 163,840 | 10 | 0.406% | +2.53% | 2.56% | +0.12% | 0.42% |
| 17 (bias table) | 327,680 | 10 | 0.287% | -0.10% | 0.19% | -0.09% | 0.20% |
| 18 | 655,360 | 10 | 0.203% | +2.42% | 2.42% | -0.00% | 0.08% |
| 20 | 2,621,440 | 10 | 0.102% | +2.40% | 2.40% | -0.02% | 0.06% |

![fig2](figures/fig2_k_not_17_bump.png)

**Standard error vs 1.04/√m** (100 runs; a 100-run SD is uncertain by about ±7%):

| K | n | runs | 1.04/√m | shipped SD | patched SD | patched mean |
|---|---|---|---|---|---|---|
| 12 | 1,000,000 | 100 | 1.625% | 1.724% | 1.725% | -0.139% |
| 14 | 1,000,000 | 100 | 0.812% | 0.832% | 0.832% | -0.006% |
| 17 | 10,000,000 | 100 | 0.287% | 0.296% | 0.296% | +0.047% |

**Input types** (real states, `optimize_injective_functions_inside_uniq = 0` so that `toString` is not stripped):
UInt64 sequential and random, UInt32, Float64, String, tuples and two arguments, for `uniqCombined` and
`uniqCombined64`. The binary equals the shipped harness in all 118 rows. 32-bit states at 1B: shipped −1.06..−1.43%,
patched −0.26..+0.13%. 64-bit states move by +0.007..+0.008% everywhere. Full table: `data/results_inputs.csv`.

## End-to-end SQL on the full builds

`ci/e2e.sh` (results in `ci/results/e2e_*.csv`), `clickhouse local`, `x = intHash64(number)` over `numbers_mt(n)`:

| query | n | shipped build | patched build | patched error |
|---|---|---|---|---|
| `uniqCombined` (K=17) | 1B | 986,825,297 | 998,569,962 | −0.14% |
| | 3B | 2,721,503,864 | 2,984,192,977 | −0.53% |
| | 10B | 5,539,748,134 | 9,956,900,070 | −0.43% |
| | 20B | 6,136,225,632 | 19,976,979,389 | −0.12% |
| | 50B | 6,195,868,816 | 50,609,917,834 | saturated: lower bound |
| | 100B | 6,195,868,816 | 50,609,917,834 | saturated: lower bound |
| `uniqCombined(12)` | 1B | 968,722,231 | 980,082,740 | −1.99% (1.04/√m = 1.6%) |
| | 20B | 6,135,865,526 | 20,001,481,509 | +0.01% |
| | 50B | 6,194,288,074 | 35,724,438,794 | saturated: lower bound |
| `uniqCombined(20)` | 1B | 987,863,546 | 999,700,212 | −0.03% |
| | 20B | 6,136,727,724 | 20,018,922,530 | +0.09% |
| | 50B | 6,195,860,266 | 50,104,083,896 | +0.21% |
| `uniqCombined64` | 20B | 19,888,118,199 | 19,889,592,194 | −0.55% (unchanged within 0.007%) |
| `uniqHLL12` | 1B | 993,103,333 | 1,005,477,434 | +0.55% (1.04/√m = 1.6%) |

These are single runs (seed 0); the 30-run tables above carry the statistics. The shipped build equals the official
26.12 binary on every row.

- **Merge order:** 20B keys split into 10 parts plus 4 tiny parts (array and hash-set mode, overlapping keys) and
  merged ascending, descending, in random order, as a two-level tree and with `arrayReduce`: always exactly the
  single-pass value (shipped 6,136,225,632; patched 19,976,979,389).
- **Empty state** and merging empty states: 0 on both.
- **K=12 corners** (0..100k values): identical below the HyperLogLog switch (exact counts); single-run differences
  around the switch are within 1.04/√m (e.g. at 2.5m = 10,240: shipped 10,361, patched 10,121).
- **States written by ClickHouse 23.8.16.40** (`uniqCombined` K=12/17/20, String, `uniqCombined64`) read correctly on
  both builds; patched values move by 0.007–0.05%.
- **Many groups, K=12:** 100,000 groups of 10,000 distinct values each (just below the K=12 switch at 10,240): sum of
  `uniqCombined(12)` is 1,015,348,262 shipped (+1.54%, every group biased the same way) vs 1,000,210,909 patched
  (+0.02%).


## ClickHouse stateless tests (full build, shipped vs patched)

All 49 tests in `tests/queries/0_stateless` that mention `uniqCombined`, `uniqHLL12` or `HyperLogLog` were run
against both builds (`ci/run_tests.sh`, `ci/compare.py`, outputs in `ci/results/`). 40 pass on the shipped build; the
other 9 fail on both builds identically (missing libraries in this build, the stateful `test.hits` dataset, adaptive
aggregator settings). With the patch, 5 references change; nothing else changes:

| test | what changes |
|---|---|
| 00212_long_shard_aggregate_function_uniq | `uniqHLL12` per group (~54k values): +18 each (+0.033% = α_m → α_∞ for m = 4096) |
| 01016_uniqCombined64 | `uniqCombined(number)` 10021957 → 10022711, `uniqCombined64(number)` 10021969 → 10022711 (now equal; see threats) |
| 01865_aggregator_overflow_row | 10020 → 10021 |
| 04511_uniq_combined_sparse_column | 20k-value cases move by ±1 |
| 05366_uniq_combined_merge_into_empty | 100k-value cases: 100314 → 100341 (K=17), 98160 → 98192 (K=12); all merge-order and container-size equalities still hold |

`05430_hyperloglog_corrupted_state` passes with the patch (corrupted rank counts still throw `INCORRECT_DATA`).

## Performance

`size()` alone (`perf/size_bench.md`, one core, real header): shipped 7–11 ns; patched 30 ns (K=12, 1M) and 117–155 ns
(K=17, 1M..20B). The extra cost is the τ series (13–22 dependent square roots), which runs only when some register is
at the cap; for K=17 that needs about 2^15 values in the group, for K=12 about 2^20.

End-to-end (`perf/groupby.sh`, 1B rows, 8 threads, best of 3, two interleaved rounds; seconds):

| query | shipped | patched |
|---|---|---|
| GROUP BY 2,000 groups × 500k values, `uniqCombined` (K=17) | 7.14 / 6.90 | 7.08 / 7.42 |
| GROUP BY 100,000 groups × 10k values, `uniqCombined(12)` | 18.45 / 18.66 | 18.53 / 19.09 |
| finalize 100,000 stored K=12 states | 0.196 / 0.187 | 0.187 / 0.201 |
| finalize 2,000 stored K=17 states | 0.032 / 0.040 | 0.031 / 0.031 |

The difference is within run-to-run noise (the box had other load). A group only pays τ after it has absorbed tens of
thousands of values, so τ is well under 1% of that group's aggregation cost. A τ fast path (series in 1 − x, or a
table) would cost bit-identity with the reference implementations and is not worth it on these numbers; τ is already
skipped when no register is at the cap.


## Prior art and the docs

- [#2073](https://github.com/ClickHouse/ClickHouse/issues/2073) (2018) proposed Ertl's estimators; closed without an
  implementation after "Is there any evidence that the proposed implementations going to be better than the
  `uniqCombined` function?" (2022).
- [#63066](https://github.com/ClickHouse/ClickHouse/issues/63066) (open): `uniqCombined` on 20B values returns 6.14B.
- [#7213](https://github.com/ClickHouse/ClickHouse/issues/7213) (2019): a 32-bit hash could count past 2^32 with a
  correction "until about 25B values". [#6078](https://github.com/ClickHouse/ClickHouse/issues/6078): `uniqCombined`
  on 1.08T rows gave 6.2B. [#94322](https://github.com/ClickHouse/ClickHouse/issues/94322) (open) asks for LogLog-Beta.
- No ClickHouse code or PR uses Ertl's estimator (`hllTau`, 1702.01284). Recent HyperLogLog PRs (#109831, #126670,
  #130149, #135181) do not change the estimator.
- The `uniqCombined` docs say the error "will raise quickly after a few tens of billions"; it is already −1.2% at 1B
  and −9% at 3B. They also describe 6-bit cells and 96 KiB; 32-bit states use 5-bit cells, 80 KiB of registers for
  K=17 (6-bit / 96 KiB is the 64-bit state). The `uniqCombined64` docs show `uniqCombined(1e10)` = 5,545,308,725.

## Reproduce

```bash
# harness, unit tests, cross-check (needs clang++ >= 17)
harness/build.sh
CLICKHOUSE=/path/to/clickhouse python3 harness/export_states.py big30   # also: big, bump, bump12, se
CLICKHOUSE=/path/to/clickhouse python3 harness/inputs_test.py
# full ClickHouse build (clang-22, ~14 GB checkout with submodules, a few hours on 8 cores)
git clone https://github.com/ClickHouse/ClickHouse && cd ClickHouse && git checkout f61dbee && git submodule update --init --recursive
cmake -S . -B build -G Ninja -DCMAKE_C_COMPILER=clang-22 -DCMAKE_CXX_COMPILER=clang++-22 -DCMAKE_BUILD_TYPE=Release \
  -DENABLE_LIBRARIES=0 -DENABLE_TESTS=0 -DENABLE_UTILS=0 -DENABLE_EMBEDDED_COMPILER=0 -DENABLE_RUST=0 -DCOMPILER_CACHE=disabled
ninja -C build clickhouse && cp build/programs/clickhouse clickhouse-shipped
patch -p1 < 0001-hyperloglog-ertl-estimator.patch && ninja -C build clickhouse && cp build/programs/clickhouse clickhouse-patched
# tests, end-to-end SQL, perf
ci/run_tests.sh clickhouse-shipped out/shipped . ci/uniq_tests.txt && ci/run_tests.sh clickhouse-patched out/patched . ci/uniq_tests.txt
python3 ci/compare.py . out/shipped out/patched
ci/e2e.sh clickhouse-shipped shipped; ci/e2e.sh clickhouse-patched patched
perf/groupby.sh clickhouse-shipped shipped; perf/groupby.sh clickhouse-patched patched
# simulation, tables, figures
cd sim && python3 hll_sim.py 17 200 && python3 bigsim.py && for K in 12 13 14 15 16; do python3 sweep.py $K 200; done && python3 sweep.py 17 100 && python3 sweep.py 18 100 && python3 sweep.py 19 50 && python3 sweep.py 20 50 && python3 sweep_fix.py; cd ..
python3 scripts/tables.py && python3 scripts/make_figures.py
```

`data/` has every result CSV and the 29 K=17 states behind fig 3 (`.bin` = RowBinary state, `.val` = value returned
by ClickHouse).
