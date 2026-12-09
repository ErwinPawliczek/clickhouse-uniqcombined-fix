"""Register-level simulation of uniqCombined(K) with a 32-bit hash, K = 12..20, n from the HLL switch (2^(K-4)) to 2^40.
Below 2^(K-4) distinct values uniqCombined is in its array / hash-set modes (exact count of distinct 32-bit hashes),
which the patch does not touch. Output: sweep_K{K}.csv with bias/RMS of shipped and Ertl estimates per n."""
import numpy as np, sys, csv
from multiprocessing import Pool
from hll_sim import regs, ch, ertl
def run(a):
    n, K, T, seed = a; rng = np.random.default_rng(seed); o = []
    for _ in range(T):
        r = regs(n, K, rng); o.append((ch(r, K, K == 17), ertl(r, K)))
    e = np.array(o) / n - 1
    return n, T, e[:, 0].mean(), e[:, 0].std(ddof=1), np.sqrt((e[:, 0]**2).mean()), e[:, 1].mean(), e[:, 1].std(ddof=1), np.sqrt((e[:, 1]**2).mean())
if __name__ == '__main__':
    K = int(sys.argv[1]); T = int(sys.argv[2])
    ns = sorted(set(int(round(x)) for x in np.logspace(np.log10(2**(K-4)), 40*np.log10(2), 60)) |
                {int(f * 2**K) for f in (2.0, 2.4, 2.5, 2.6, 3.0, 4.0, 5.0)})
    with Pool(8) as P:
        res = P.map(run, [(n, K, T, 1000003 * K + i) for i, n in enumerate(ns)])
    with open(f'sweep_K{K}.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['n', 'trials', 'ship_bias', 'ship_sd', 'ship_rms', 'ertl_bias', 'ertl_sd', 'ertl_rms']); w.writerows(res)
    print(K, 'done')
