"""Recompute sweep rows whose Ertl estimate was inf (fully saturated registers) using the clamped hll_sim.ertl."""
import csv, sys, math
from multiprocessing import Pool
from sweep import run
if __name__ == '__main__':
    jobs = []; data = {}
    for K in range(12, 21):
        rows = list(csv.reader(open(f'sweep_K{K}.csv'))); data[K] = rows
        for i, r in enumerate(rows[1:], 1):
            if not all(math.isfinite(float(x)) for x in r[2:]):
                jobs.append((K, i, int(r[0]), int(r[1])))
    print(len(jobs), 'rows to redo', flush=True)
    with Pool(4) as P:
        res = P.map(run, [(n, K, T, 7777 * K + i) for K, i, n, T in jobs])
    for (K, i, n, T), o in zip(jobs, res): data[K][i] = list(o)
    for K in data:
        with open(f'sweep_K{K}.csv', 'w', newline='') as f: csv.writer(f).writerows(data[K])
    print('fixed', flush=True)
