# ClickHouse `uniqCombined`: a drop-in estimator fix for 32-bit states

`uniqCombined` is ClickHouse's default "approximate count distinct" (HyperLogLog-based). For numeric arguments it uses a
32-bit hash, and its final estimate uses the classic HyperLogLog formula plus hand-made corrections. Two things go wrong:

1. **Above about 1B distinct values it undercounts, then collapses**: −1.3% at 1B, −9% at 3B, −45% at 10B, −69% at 20B
   (open issue [#63066](https://github.com/ClickHouse/ClickHouse/issues/63066), "`uniqCombined` is wrong").
2. **For any precision K other than the default 17 there is a +2.4% jump** at n = 2.5·2^K, where the code switches
   from LinearCounting to raw HyperLogLog. Only K=17 has an empirical bias table; the code says the generator script
   "doesn't work" (`AggregateFunctionUniqCombined.h`).

Replacing only the final formula with **Otmar Ertl's improved estimator** (2017, [arXiv:1702.01284](https://arxiv.org/abs/1702.01284),
section 4) fixes both, from the same registers. The stored state format does not change, so existing states in tables
and materialized views give the corrected answer once the code is updated.

**Credit and honesty:** the estimator is Ertl's, not ours. What this repo adds is the evidence on real ClickHouse states
and a small patch. Ertl's estimator was proposed for ClickHouse in [#2073](https://github.com/ClickHouse/ClickHouse/issues/2073)
(2018), where the open question was "Is there any evidence that the proposed implementations going to be better than
the `uniqCombined` function?". This is meant as that evidence.

![fig1](figures/fig1_uniqcombined_large_n.png)

## The code today

`src/Common/HyperLogLogCounter.h` ([master @ f61dbee](https://github.com/ClickHouse/ClickHouse/blob/f61dbeefb5a78a42fd5dfc4fa55d04a0a2ab1730/src/Common/HyperLogLogCounter.h#L705-L783)):

```cpp
double raw_estimate = alpha_m * bucket_count * bucket_count / denominator.get();
...
if (raw_estimate > (pow2_32 / 30.0))
    fixed_estimate = raw_estimate;                        // no correction above 2^32/30 (removed in #1844, 2018)
else
    fixed_estimate = applyCorrection(raw_estimate);        // LinearCounting below 2.5m, or the K=17 bias table
```

With a 32-bit hash and K=17, each register holds at most rank 32 − 17 + 1 = 16. The raw formula assumes registers are
unbounded. By 1B distinct values about 21% of registers sit at the cap, by 10B about 90% (fig 3), and the raw formula
undercounts more and more.

## The fix

`patch/0001-hyperloglog-ertl-estimator.patch` (one file, +67 −33 lines). For `HyperLogLogMode::FullFeatured`, `size()` now
returns Ertl's estimator, computed from the histogram of register values C_0..C_(q+1), with q = 32 − K:

```
z = m·τ(1 − C_(q+1)/m);  for k = q..1: z = (z + C_k)/2;  z += m·σ(C_0/m);  estimate = m² / (2 ln 2 · z)
σ(x) = x + Σ_k≥1 x^(2^k)·2^(k−1)       (empty registers: replaces LinearCounting and the bias table)
τ(x) = (1 − x − Σ_k≥1 (1 − x^(2^−k))²·2^−k)/3   (registers at the cap: replaces the missing large-range correction)
```

- No empirical constants, no table, no thresholds.
- For K ≥ 12 (all `uniqCombined` precisions) the histogram is already kept in the state (`Denominator::rank_count`), so
  `size()` stays O(max_rank). For the compact denominator the registers are scanned once.
- Serialization, insert and merge are untouched. Other modes (Raw, LinearCounting, BiasCorrected) are untouched.

## How it was verified

- **Real states:** the official `clickhouse` binary (26.12.1.2132, `clickhouse local`) exported
  `uniqCombined(K)(x)` and `uniqCombinedState(K)(x)` for `x = intHash64(number + seed·10^11)` over `numbers_mt(n)`.
- **Real header:** `harness/` compiles the real `HyperLogLogCounter.h` twice, shipped (master) and patched, with only the
  I/O and exception headers stubbed (`harness/shim`). It reads each exported state and calls `size()`.
- **Check:** for all 2,069 exported states the shipped harness returns exactly the number the ClickHouse binary
  returned, so the harness is the real code path. The patched harness is then the patched code on the same state.
- **Independent second computation:** a register-level simulation in Python (`sim/hll_sim.py`, exact model of 32-bit
  hashes, bucket choice and rank cap) reproduces the shipped curve and the maintainers' own number in #63066
  (20B → 6.14B; simulation −69.25%, real −69.32%).
- `harness/unit.cpp`: the patched estimate is identical from stored rank counts and from a register scan, after merges,
  and 0 for an empty counter.

## Results (real ClickHouse states)

**K = 17 (default), 32-bit hash:**

| distinct values | runs | shipped mean (min..max) | patched mean (min..max) |
|---|---|---|---|
| 1,000,000 | 5 | -0.18% (-0.63..+0.37) | -0.17% (-0.62..+0.38) |
| 100,000,000 | 5 | -0.08% (-0.49..+0.50) | -0.06% (-0.47..+0.52) |
| 1,000,000,000 | 5 | -1.27% (-1.49..-0.94) | -0.10% (-0.32..+0.25) |
| 3,000,000,000 | 5 | -9.05% (-9.28..-8.62) | -0.22% (-0.53..+0.32) |
| 6,000,000,000 | 3 | -25.52% (-25.55..-25.46) | -0.19% (-0.32..-0.02) |
| 10,000,000,000 | 3 | -44.57% (-44.60..-44.52) | -0.22% (-0.43..+0.03) |
| 20,000,000,000 | 3 | -69.32% (-69.33..-69.31) | -0.14% (-0.78..+0.49) |

**K ≠ 17 at the switch point n = 2.5·2^K** (K=17 has the bias table, so no jump):

| K | n = 2.5·2^K | runs | 1.04/√m | shipped bias | shipped RMS | patched bias | patched RMS |
|---|---|---|---|---|---|---|---|
| 12 | 10,240 | 200 | 1.625% | +2.44% | 2.91% | +0.16% | 1.39% |
| 14 | 40,960 | 200 | 0.812% | +2.44% | 2.52% | +0.03% | 0.66% |
| 16 | 163,840 | 10 | 0.406% | +2.53% | 2.56% | +0.12% | 0.42% |
| 17 (bias table) | 327,680 | 10 | 0.287% | -0.10% | 0.19% | -0.09% | 0.20% |
| 18 | 655,360 | 10 | 0.203% | +2.42% | 2.42% | -0.00% | 0.08% |
| 20 | 2,621,440 | 10 | 0.102% | +2.40% | 2.40% | -0.02% | 0.06% |

![fig2](figures/fig2_k_not_17_bump.png)

**Standard error vs the textbook 1.04/√m** (100 independent runs; a 100-run SD is uncertain by about ±7%):

| K | n | runs | 1.04/√m | shipped SD | patched SD | patched mean |
|---|---|---|---|---|---|---|
| 12 | 1,000,000 | 100 | 1.625% | 1.724% | 1.725% | -0.139% |
| 14 | 1,000,000 | 100 | 0.812% | 0.832% | 0.832% | -0.006% |
| 17 | 10,000,000 | 100 | 0.287% | 0.296% | 0.296% | +0.047% |

Away from the problem regions, shipped and patched agree to a few hundredths of a percent, and both match 1.04/√m. At
large n the simulation shows the patched error staying near 1.04/√m:

simulation, K=17, 200 runs per point (RMS error, %):
| n | shipped | Ertl |
|---|---|---|
| 1.06e+06 | 0.28 | 0.28 |
| 1.12e+08 | 0.30 | 0.30 |
| 1.15e+09 | 1.58 | 0.29 |
| 3.25e+09 | 10.21 | 0.30 |
| 5.46e+09 | 22.45 | 0.29 |
| 9.17e+09 | 41.11 | 0.34 |
| 2e+10 | 69.25 | 0.59 |

![fig3](figures/fig3_mechanism_register_cap.png)

## Caveats

- The estimator is from Ertl (2017); Redis has used it since 2018. Nothing here is new math.
- Real-state runs per point are small at the largest n (3–5) because each 20B run scans 20B rows; the simulation
  (200 runs per point) carries the RMS numbers. Patched RMS below 1.04/√m at K=18/20 is 10-run noise.
- 32-bit states still have an information limit: past roughly 2·10^10 almost every register is at the cap, and the
  error grows (simulation: 0.6% RMS at 2·10^10). An all-capped state returns a huge number instead of a lower bound.
  `uniqCombined64` remains the right choice for very large sets; this patch fixes existing 32-bit states and queries.
- The answers of `uniqCombined` change slightly everywhere (by about 0.01–0.02% in the normal range), so ClickHouse's test
  references with exact `uniqCombined` / `uniqHLL12` outputs would need updating. The K=17 bias table becomes unused.
- This is the patched header compiled in a harness, not a full ClickHouse build, and the patch has not been through
  ClickHouse CI.
- `uniqHLL12` uses the same class and also changes; its separate small-n problem (weak `intHash32` low bits, #1844)
  is a hash issue this patch does not address.

## Reproduce

```bash
harness/build.sh                      # fetches the header at f61dbee, applies the patch, builds, runs unit test + K=17 states
CLICKHOUSE=/path/to/clickhouse python3 harness/export_states.py big   # also: bump, bump12, se
python3 scripts/tables.py && python3 scripts/make_figures.py
cd sim && python3 hll_sim.py 17 200   # simulation
```

`data/` has every result CSV and the 29 K=17 states behind the first table (`.bin` = RowBinary state, `.val` = value
returned by ClickHouse).
