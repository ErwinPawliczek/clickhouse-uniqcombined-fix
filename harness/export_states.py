"""Export real uniqCombined(K) states from the clickhouse binary and evaluate them with the shipped and patched header.
Writes results.csv: K,n,seed,binary_value,shipped_harness,patched_harness"""
import subprocess, struct, os, sys, csv, itertools
CH=os.environ.get('CLICKHOUSE','clickhouse'); os.makedirs('states',exist_ok=True)
def export(K,n,seed):
    path=f'states/K{K}_n{n}_s{seed}.bin'
    if not os.path.exists(path+'.val'):
        q=(f"SELECT uniqCombined({K})(x), uniqCombinedState({K})(x) FROM "
           f"(SELECT intHash64(number + {seed}*100000000000) AS x FROM numbers_mt({n})) FORMAT RowBinary")
        out=subprocess.run([CH,'local','--path','/tmp/ch_export','-q',q],capture_output=True,check=True).stdout
        val=struct.unpack('<Q',out[:8])[0]
        open(path,'wb').write(out[8:]); open(path+'.val','w').write(str(val))
    return path,int(open(path+'.val').read())
def harness(exe,K,paths):
    out=subprocess.run([os.path.join(os.path.dirname(os.path.abspath(__file__)),exe),str(K)]+paths,capture_output=True,text=True,check=True).stdout.split('\n')
    return [int(l.split()[1]) for l in out if l]
def run(jobs,outfile):
    rows=[]
    for K,group in itertools.groupby(sorted(jobs),key=lambda j:j[0]):
        group=list(group); ex=[export(*j) for j in group]
        paths=[p for p,_ in ex]
        sh=harness('./h_shipped',K,paths); pa=harness('./h_patched',K,paths)
        for (K_,n,s),(p,v),a,b in zip(group,ex,sh,pa): rows.append((K_,n,s,v,a,b))
        print(K, len(group), 'done', flush=True)
    with open(outfile,'w',newline='') as f:
        w=csv.writer(f); w.writerow(['K','n','seed','binary','shipped_harness','patched_harness']); w.writerows(rows)
    bad=[r for r in rows if r[3]!=r[4]]
    print('rows',len(rows),'binary != shipped_harness:',len(bad))
if __name__=='__main__':
    which=sys.argv[1]
    if which=='big':
        jobs=[(17,n,s) for n in [10**6,10**8,10**9,3*10**9] for s in range(5)]+[(17,n,s) for n in [6*10**9,10**10,2*10**10] for s in range(3)]
        run(jobs,'results_big.csv')
    elif which=='bump':
        jobs=[(K,int(x*2**K),s) for K in [12,14,16,17,18,20] for x in [1.5,2.0,2.4,2.5,2.6,3.0,3.5,4.0,6.0] for s in range(10)]
        run(jobs,'results_bump.csv')
    elif which=='se':
        jobs=[(K,n,s) for K,ns in [(12,[10**6]),(14,[10**6]),(17,[10**7])] for n in ns for s in range(100)]
        run(jobs,'results_se.csv')
if __name__=='__main__' and sys.argv[1]=='bump12':
    jobs=[(K,int(x*2**K),s) for K in [12,14] for x in [2.0,2.5,3.0] for s in range(1000,1200)]
    run(jobs,'results_bump12.csv')
if __name__=='__main__' and sys.argv[1]=='big30':
    jobs=[(17,n,s) for n in [10**9,3*10**9,6*10**9,10**10,2*10**10] for s in range(30)]
    run(jobs,'results_big30.csv')
