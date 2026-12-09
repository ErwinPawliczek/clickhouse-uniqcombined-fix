"""1000 simulated runs per point for K=17 at 1B..20B (validated against real states)."""
import numpy as np, csv
from multiprocessing import Pool
from hll_sim import regs, ch, ertl
def run(a):
    n, seed = a; rng = np.random.default_rng(seed); r = regs(n, 17, rng); return n, ch(r, 17, True) / n - 1, ertl(r, 17) / n - 1
if __name__ == '__main__':
    jobs = [(n, 7777 * i + j) for i, n in enumerate([10**9, 3*10**9, 6*10**9, 10**10, 2*10**10]) for j in range(1000)]
    with Pool(8) as P: res = P.map(run, jobs, chunksize=20)
    with open('bigsim_K17.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['n', 'e_ship', 'e_ertl']); w.writerows(res)
