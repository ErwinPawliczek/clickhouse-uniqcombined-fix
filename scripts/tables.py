"""Prints the result tables in README.md from data/ and sim/."""
import pandas as pd, numpy as np, os
rms = lambda e: np.sqrt((e**2).mean())
os.chdir(os.path.join(os.path.dirname(__file__), '..'))
def load(f):
    d = pd.read_csv(f); d['es'] = 100 * (d.shipped_harness / d.n - 1); d['ep'] = 100 * (d.patched_harness / d.n - 1); return d
from scipy import stats
big = load('data/results_big30.csv')
print('| distinct values | runs | shipped mean [95% CI] | shipped RMS | patched mean [95% CI] | patched RMS | patched min..max |\n|---|---|---|---|---|---|---|')
ci = lambda e: stats.t.ppf(.975, len(e) - 1) * e.std(ddof=1) / np.sqrt(len(e))
for n, g in big.groupby('n'):
    print(f'| {n:,} | {len(g)} | {g.es.mean():+.2f}% [{g.es.mean()-ci(g.es):+.2f}, {g.es.mean()+ci(g.es):+.2f}] | {rms(g.es):.2f}% | '
          f'{g.ep.mean():+.3f}% [{g.ep.mean()-ci(g.ep):+.3f}, {g.ep.mean()+ci(g.ep):+.3f}] | {rms(g.ep):.3f}% | {g.ep.min():+.2f}..{g.ep.max():+.2f} |')
bs = pd.read_csv('sim/bigsim_K17.csv')
print('\nsimulation, K=17, 1000 runs per point:\n| n | shipped mean | patched mean | patched RMS | patched 99th pct of abs error | share of runs off by >1% | worst run |\n|---|---|---|---|---|---|---|')
for n, g in bs.groupby('n'):
    e = 100 * g.e_ertl
    print(f'| {n:,} | {100*g.e_ship.mean():+.2f}% | {e.mean():+.3f}% | {rms(e):.3f}% | {np.percentile(e.abs(), 99):.2f}% | {100*(e.abs() > 1).mean():.1f}% | {e.abs().max():.2f}% |')
inp = pd.read_csv('data/results_inputs.csv'); inp['es'] = 100 * (inp.shipped_harness / inp.n - 1); inp['ep'] = 100 * (inp.patched_harness / inp.n - 1)
inp['ok'] = inp.binary == inp.shipped_harness
print('\ninput types (binary == shipped harness in every row: %s):\n| function | input | hash | n | runs | shipped mean | patched mean |\n|---|---|---|---|---|---|---|' % inp.ok.all())
for (f, i, h, n), g in inp.groupby(['function', 'input', 'hash_bits', 'n']):
    print(f'| {f} | {i} | {h}-bit | {n:,} | {len(g)} | {g.es.mean():+.3f}% | {g.ep.mean():+.3f}% |')
print('\nsweep (simulation): patched RMS / (1.04/sqrt m), 32-bit hash\n| K | 1.04/√m | worst ratio, 2^(K-4) .. 1e10 | ratio at ~2e10 | patched RMS at ~5e10 | shipped worst ratio below 1e9 |\n|---|---|---|---|---|---|')
for K in range(12, 21):
    d = pd.read_csv(f'sim/sweep_K{K}.csv'); th = 1.04 / np.sqrt(2.0**K); d['r'] = d.ertl_rms / th
    r2 = d.iloc[(np.log(d.n / 2e10)).abs().argmin()]; r5 = d.iloc[(np.log(d.n / 5e10)).abs().argmin()]
    print(f'| {K} | {100*th:.3f}% | {d[d.n <= 1e10].r.max():.2f} | {r2.r:.1f} (n={r2.n:.2g}) | {100*r5.ertl_rms:.1f}% (n={r5.n:.2g}) | {(d[d.n <= 1e9].ship_rms / th).max():.1f} |')
bump = load('data/results_bump.csv'); b12 = load('data/results_bump12.csv')
bump = pd.concat([bump[~bump.K.isin([12, 14])], b12]); bump = bump[np.isclose(bump.n / 2.0**bump.K, 2.5, atol=1e-3)]
print('\n| K | n = 2.5·2^K | runs | 1.04/√m | shipped bias | shipped RMS | patched bias | patched RMS |\n|---|---|---|---|---|---|---|---|')
for K, g in bump.groupby('K'):
    print(f'| {K}{" (bias table)" if K == 17 else ""} | {g.n.iloc[0]:,} | {len(g)} | {104/np.sqrt(2**K):.3f}% | {g.es.mean():+.2f}% | {rms(g.es):.2f}% | {g.ep.mean():+.2f}% | {rms(g.ep):.2f}% |')
se = load('data/results_se.csv')
print('\n| K | n | runs | 1.04/√m | shipped SD | patched SD | patched mean |\n|---|---|---|---|---|---|---|')
for K, g in se.groupby('K'):
    print(f'| {K} | {g.n.iloc[0]:,} | {len(g)} | {104/np.sqrt(2**K):.3f}% | {g.es.std():.3f}% | {g.ep.std():.3f}% | {g.ep.mean():+.3f}% |')
s = np.loadtxt('sim/hll_p17.txt')
print('\nsimulation, K=17, 200 runs per point (RMS error, %):\n| n | shipped | Ertl |\n|---|---|---|')
for n in [1e6, 1e8, 1.15e9, 3.25e9, 5.46e9, 9.17e9, 2e10]:
    r = s[np.argmin(abs(np.log(s[:, 0] / n)))]
    print(f'| {r[0]:.3g} | {100*r[4]:.2f} | {100*r[6]:.2f} |')
