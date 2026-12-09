"""Prints the result tables in README.md from data/ and sim/."""
import pandas as pd, numpy as np, os
os.chdir(os.path.join(os.path.dirname(__file__), '..'))
def load(f):
    d = pd.read_csv(f); d['es'] = 100 * (d.shipped_harness / d.n - 1); d['ep'] = 100 * (d.patched_harness / d.n - 1); return d
rms = lambda e: np.sqrt((e**2).mean())
big = load('data/results_big.csv')
print('| distinct values | runs | shipped mean (min..max) | patched mean (min..max) |\n|---|---|---|---|')
for n, g in big.groupby('n'):
    print(f'| {n:,} | {len(g)} | {g.es.mean():+.2f}% ({g.es.min():+.2f}..{g.es.max():+.2f}) | {g.ep.mean():+.2f}% ({g.ep.min():+.2f}..{g.ep.max():+.2f}) |')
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
