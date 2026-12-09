`size()` on one real state, harness (real header, clang -O2), pinned to one core, best of 3 x 2M calls. The box had
other load (load average ~5), so treat these as approximate.

| state | shipped | patched |
|---|---|---|
| K=12, 1M values | 7.3 ns | 29.7 ns |
| K=17, 1M values | 9.1 ns | 116.6 ns |
| K=17, 100M values | 11.0 ns | 137.6 ns |
| K=17, 1B values | 8.7 ns | 143.3 ns |
| K=17, 10B values | 8.4 ns | 152.2 ns |
| K=17, 20B values | 7.3 ns | 155.3 ns |

The patched cost is almost all τ: about 13–22 dependent square roots whenever at least one register is at the cap,
which for K=17 happens from about 2^15 values on. τ is already skipped when no register is at the cap.
