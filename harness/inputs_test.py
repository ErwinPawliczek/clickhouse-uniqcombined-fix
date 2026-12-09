"""Different argument types through uniqCombined / uniqCombined64, exported from the real binary and evaluated with the
shipped and patched header. Width (32/64-bit hash state) is inferred from the state size."""
import subprocess, struct, os, sys, csv
CH = os.environ.get('CLICKHOUSE', 'clickhouse'); HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs('states_inputs', exist_ok=True)
EXPR = {
    'UInt64 sequential': 'number',
    'UInt64 random': 'intHash64(number + {s}*100000000000)',
    'UInt32': 'toUInt32(number)',
    'String': "toString(number + {s}*100000000000)",
    'two args': 'number, {s}',
    'tuple': 'tuple(number, {s})',
    'Float64': 'toFloat64(number) + {s}*1e11',
}
def state_size(K, bits):
    max_rank = bits - K + 1
    return 1 + (2**K * (5 if bits == 32 else 6)) // 8 + 4 * (max_rank + 1) + (4 if K >= 16 else 2)
def run(fn, K, label, n, s):
    expr = EXPR[label].format(s=s)
    path = f'states_inputs/{fn}_K{K}_{label.replace(" ", "_")}_n{n}_s{s}.bin'
    if not os.path.exists(path + '.val'):
        q = f"SELECT {fn}({K})({expr}), {fn}State({K})({expr}) FROM numbers_mt({n}) SETTINGS optimize_injective_functions_inside_uniq = 0 FORMAT RowBinary"
        out = subprocess.run([CH, 'local', '--path', '/tmp/ch_inputs', '-q', q], capture_output=True, check=True).stdout
        open(path, 'wb').write(out[8:]); open(path + '.val', 'w').write(str(struct.unpack('<Q', out[:8])[0]))
    size = os.path.getsize(path); val = int(open(path + '.val').read())
    bits = 32 if size == state_size(K, 32) else 64 if size == state_size(K, 64) else None
    if bits is None:
        return fn, K, label, n, s, val, 'not-HLL-mode', '', ''
    arg = f'{K}' + ('/64' if bits == 64 else '')
    sh = int(subprocess.run([os.path.join(HERE, 'h_shipped'), arg, path], capture_output=True, text=True, check=True).stdout.split()[1])
    pa = int(subprocess.run([os.path.join(HERE, 'h_patched'), arg, path], capture_output=True, text=True, check=True).stdout.split()[1])
    return fn, K, label, n, s, val, bits, sh, pa
if __name__ == '__main__':
    rows = []
    for fn in ['uniqCombined', 'uniqCombined64']:
        for label in EXPR:
            for n in [10**6, 10**8, 10**9]:
                for s in range(3):
                    if label in ('String', 'Float64') and n > 10**8 and s > 0: continue
                    rows.append(run(fn, 17, label, n, s)); print(rows[-1], flush=True)
    with open('../data/results_inputs.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['function', 'K', 'input', 'n', 'seed', 'binary', 'hash_bits', 'shipped_harness', 'patched_harness']); w.writerows(rows)
