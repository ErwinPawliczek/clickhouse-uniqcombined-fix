"""Compare stateless test outputs of the shipped and patched builds with each other and with the .reference files.
Usage: compare.py <ClickHouse src> <shipped out dir> <patched out dir> > report.md"""
import sys, os, difflib, jinja2
src, A, B = sys.argv[1:4]; R = os.path.join(src, 'tests/queries/0_stateless')
def ref(b):
    p = os.path.join(R, b + '.reference')
    if os.path.exists(p): return open(p, errors='replace').read()
    return jinja2.Template(open(p + '.j2').read()).render() + '\n'
rd = lambda d, b: open(os.path.join(d, b + '.stdout'), errors='replace').read()
names = sorted(f[:-7] for f in os.listdir(A) if f.endswith('.stdout'))
print('| test | shipped vs reference | patched vs reference | patched vs shipped |\n|---|---|---|---|')
details = []
for b in names:
    r, a, p = ref(b), rd(A, b), rd(B, b)
    ok = lambda x: 'pass' if x == r else 'FAIL'
    same = 'identical' if a == p else f'{sum(1 for l in difflib.unified_diff(a.splitlines(), p.splitlines(), n=0) if l[:1] in "+-" and l[:3] not in ("+++", "---"))//2} lines differ'
    print(f'| {b} | {ok(a)} | {ok(p)} | {same} |')
    if a != p: details.append((b, ''.join(difflib.unified_diff(a.splitlines(1), p.splitlines(1), 'shipped', 'patched', n=1))))
for b, d in details:
    print(f'\n### {b}\n```diff\n{d[:4000]}\n```')
