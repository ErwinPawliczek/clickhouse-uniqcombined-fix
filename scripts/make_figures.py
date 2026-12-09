"""Figures from data/ (real ClickHouse states) and sim/hll_p17.txt (register-level simulation)."""
import pandas as pd, numpy as np, matplotlib, os, glob, sys
matplotlib.use('Agg'); import matplotlib.pyplot as plt
os.chdir(os.path.join(os.path.dirname(__file__), '..'))
plt.rcParams.update({'font.size': 11, 'axes.spines.top': False, 'axes.spines.right': False})
RED, BLUE = '#d62728', '#1f77b4'

def load(f):
    d = pd.read_csv(f); d['es'] = 100 * (d.shipped_harness / d.n - 1); d['ep'] = 100 * (d.patched_harness / d.n - 1); return d

# Figure 1: headline, K = 17 (default), 32-bit hash. Points: 30 real states per n (mean, 95% CI as error bar, min..max as
# thin line). Curves: register-level simulation (sim/hll_p17.txt, 200 runs per point).
sim = np.loadtxt('sim/hll_p17.txt'); big = load('data/results_big30.csv')
g = big.groupby('n').agg(s=('es', 'mean'), ss=('es', 'std'), smin=('es', 'min'), smax=('es', 'max'),
                         p=('ep', 'mean'), ps=('ep', 'std'), pmin=('ep', 'min'), pmax=('ep', 'max'), k=('ep', 'size')).reset_index()
fig, ax = plt.subplots(figsize=(8, 4.8))
ax.semilogx(sim[:, 0], 100 * sim[:, 1], color=RED, lw=1.5, alpha=.5, label='shipped formula (simulation)')
ax.semilogx(sim[:, 0], 100 * sim[:, 3], color=BLUE, lw=1.5, alpha=.5, label='Ertl formula (simulation)')
ax.vlines(g.n, g.smin, g.smax, color=RED, lw=1); ax.vlines(g.n * 1.04, g.pmin, g.pmax, color=BLUE, lw=1)
ax.plot(g.n, g.s, 's', color=RED, ms=7, label='shipped, 30 real ClickHouse states per point (min..max)')
ax.plot(g.n * 1.04, g.p, 'o', color=BLUE, ms=7, label='patched, same real states (min..max)')
ax.axvline(2**32, color='gray', ls=':', lw=1); ax.text(2**32 * 1.08, -40, '$2^{32}$', color='gray')
for _, r in g.iterrows():
    ax.annotate(f'{r.s:.0f}%' if abs(r.s) >= 2 else f'{r.s:.1f}%', (r.n, r.s), textcoords='offset points', xytext=(-34, -4), color=RED, fontsize=9)
ax.set_xlim(5e5, 2.6e10); ax.set_ylim(-75, 5)
ax.set_xlabel('true number of distinct values'); ax.set_ylabel('error of uniqCombined (%)')
ax.set_title('ClickHouse uniqCombined, default K=17: same 80 KiB state, two formulas')
ax.legend(loc='lower left', fontsize=9, frameon=False); ax.grid(alpha=.25)
fig.tight_layout(); fig.savefig('figures/fig1_uniqcombined_large_n.png', dpi=200)

# Figure 2: K != 17, error at n = 2.5 * 2^K, where the shipped code switches from LinearCounting to raw HyperLogLog
bump = load('data/results_bump.csv'); b12 = load('data/results_bump12.csv')
bump = pd.concat([bump[~bump.K.isin([12, 14])], b12])
bump = bump[np.isclose(bump.n / 2.0**bump.K, 2.5, atol=1e-3)]
rms = lambda e: np.sqrt((e**2).mean())
t = bump.groupby('K').agg(runs=('seed', 'size'), s=('es', 'mean'), p=('ep', 'mean'), rs=('es', rms), rp=('ep', rms)).reset_index()
t['theory'] = 104 / np.sqrt(2.0**t.K)
fig, axes = plt.subplots(1, 2, figsize=(10, 4.2)); x = np.arange(len(t)); w = .38
axes[0].bar(x - w/2, t.s, w, color=RED, label='shipped'); axes[0].bar(x + w/2, t.p, w, color=BLUE, label='patched (Ertl)')
axes[0].set_ylabel('mean error (%)'); axes[0].set_title('bias at n = 2.5·2^K')
axes[1].bar(x - w/2, t.rs / t.theory, w, color=RED); axes[1].bar(x + w/2, t.rp / t.theory, w, color=BLUE)
axes[1].axhline(1, color='gray', ls=':', lw=1); axes[1].set_ylabel('RMS error / (1.04/√m)'); axes[1].set_title('RMS error vs. the textbook 1.04/√m')
for _, r in t.iterrows():
    i = list(t.K).index(r.K); axes[1].text(i - w/2, r.rs / r.theory, f'{r.rs / r.theory:.1f}×', ha='center', va='bottom', fontsize=8)
for ax in axes:
    ax.set_xticks(x); ax.set_xticklabels([f'K={k}' + ('\n(table)' if k == 17 else '') for k in t.K]); ax.grid(alpha=.25, axis='y')
axes[0].set_ylim(-0.3, 3.1); axes[0].legend(frameon=False, ncol=2, loc='upper center')
fig.suptitle('uniqCombined(K): only K=17 has a bias table; other K jump at the switch (real ClickHouse states)', fontsize=11)
fig.tight_layout(); fig.savefig('figures/fig2_k_not_17_bump.png', dpi=200)
print(t.round(3).to_string())

# Figure 3: mechanism, share of registers at the cap (rank 16) vs the shipped error
sys.path.insert(0, 'scripts'); from decode_state import decode
rows = []
for f in sorted(glob.glob('data/states_k17/*.bin')):
    n = int(f.split('_n')[1].split('_')[0]); r = decode(f, 17)
    rows.append((n, (r == 16).mean() * 100, 100 * (int(open(f + '.val').read()) / n - 1)))
m = pd.DataFrame(rows, columns=['n', 'cap', 'err']).groupby('n').mean().reset_index()
fig, ax = plt.subplots(figsize=(7.5, 4.4)); ax2 = ax.twinx()
ax.semilogx(m.n, m.cap, '-o', color='k', label='registers stuck at the cap (rank 16)')
ax2.semilogx(m.n, -m.err, '-s', color=RED, label='shipped undercount')
ax.set_xlabel('true number of distinct values'); ax.set_ylabel('% of registers at the cap'); ax2.set_ylabel('shipped undercount (%)', color=RED)
ax.set_title('why: a 32-bit hash caps K=17 registers at 16;\nthe shipped formula ignores the cap, Ertl\'s τ term models it')
h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels(); ax.legend(h1 + h2, l1 + l2, loc='upper left', frameon=False, fontsize=9)
ax.grid(alpha=.25); ax2.spines['right'].set_visible(True); fig.tight_layout(); fig.savefig('figures/fig3_mechanism_register_cap.png', dpi=200)
print(m.to_string())

# Figure 4: sweep K = 12..20, n from the HLL switch (2^(K-4)) to 2^40, simulation; RMS error relative to 1.04/sqrt(m)
fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), sharex=True)
cm = plt.get_cmap('viridis')
for K in range(12, 21):
    d = pd.read_csv(f'sim/sweep_K{K}.csv').sort_values('n'); th = 1.04 / np.sqrt(2.0**K); c = cm((K - 12) / 8)
    axes[0].loglog(d.n, d.ship_rms / th, color=c, lw=1.2, label=f'K={K}')
    axes[1].loglog(d.n, d.ertl_rms / th, color=c, lw=1.2, label=f'K={K}')
for ax, t in zip(axes, ['shipped', 'patched (Ertl, with saturation clamp)']):
    ax.axhline(1, color='gray', ls=':', lw=1); ax.axvline(2**32, color='gray', ls=':', lw=1)
    ax.set_title(t); ax.set_xlabel('true number of distinct values'); ax.grid(alpha=.25); ax.set_ylim(0.5, 2e3)
axes[0].set_ylabel('RMS error / (1.04/√m)'); axes[1].legend(fontsize=8, frameon=False, ncol=3, loc='upper left')
axes[1].text(4e10, 0.6, 'state saturates:\nlower bound only', fontsize=8, color='gray')
fig.suptitle('uniqCombined(K), 32-bit hash, register-level simulation (50-200 runs per point)', fontsize=11)
fig.tight_layout(); fig.savefig('figures/fig4_sweep_k12_20.png', dpi=200)
