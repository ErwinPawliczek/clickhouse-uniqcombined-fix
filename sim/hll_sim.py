import numpy as np, json, sys
from multiprocessing import Pool
B=json.load(open('uc_bias.json')); RAW=np.array(B['raw']); BIAS=np.array(B['bias'])
def regs(n,p,rng,hbits=32):
    m=1<<p; q=hbits-p; cap=q+1
    k=rng.multinomial(n,np.full(m,1.0/m))
    U=rng.random(m)
    with np.errstate(divide='ignore',invalid='ignore'):
        x=-np.expm1(np.log(U)/np.maximum(k,1))
        r=np.ceil(-np.log2(x))
    r=np.minimum(r,cap); r[k==0]=0
    return r.astype(int)
def alpha(m): return 0.7213/(1+1.079/m)
def getbias(raw):
    i=np.searchsorted(RAW,raw)
    if i>=len(RAW): return BIAS[-1]
    if i==0: return BIAS[0]
    e1,e2=RAW[i-1],RAW[i]; b1,b2=BIAS[i-1],BIAS[i]
    return b1+(b2-b1)/(e2-e1)*(raw-e1)
def ch(r,p,biased):
    m=1<<p; raw=alpha(m)*m*m/np.sum(2.0**-r); zeros=np.sum(r==0)
    if raw>2**32/30: return raw
    lin=m*np.log(m/zeros) if zeros else None
    if not biased:
        return (lin if lin is not None else raw) if raw<=2.5*m else raw
    f=raw-getbias(raw) if raw<=5*m else raw
    L=lin if lin is not None else f
    return L if L<177700 else f
def sigma(x):
    if x==1: return np.inf
    y=1.0;z=x;s=x
    while True:
        x=x*x; zp=z; z+=x*y; y*=2
        if z==zp: return z
def tau(x):
    if x==0 or x==1: return 0.0
    y=1.0;z=1-x
    while True:
        x=np.sqrt(x); zp=z; y*=0.5; z-=(1-x)**2*y
        if z==zp: return z/3
def ertl(r,p,hbits=32):
    m=1<<p;q=hbits-p
    C=np.bincount(r,minlength=q+2)
    if C[q+1]==m:   # all registers saturated: same clamp as the C++ patch
        C[q+1]-=1; C[q]+=1
    z=m*tau(1-C[q+1]/m)
    for k in range(q,0,-1): z=0.5*(z+C[k])
    z+=m*sigma(C[0]/m)
    return m*m/(2*np.log(2))/z
def run(args):
    n,p,T,seed=args; rng=np.random.default_rng(seed); out=[]
    for t in range(T):
        r=regs(n,p,rng)
        out.append((ch(r,p,p==17),ch(r,p,False),ertl(r,p)))
    return n,np.array(out)
if __name__=='__main__':
    p=int(sys.argv[1]); T=int(sys.argv[2])
    ns=[int(x) for x in np.unique(np.round(np.logspace(4,10.3,57)))]
    with Pool(8) as P: res=P.map(run,[(n,p,T,i*7919+p) for i,n in enumerate(ns)])
    rows=[]
    for n,a in res:
        e=a/n-1
        rows.append([n]+list(e.mean(0))+list(np.sqrt((e**2).mean(0))))
    np.savetxt(f'hll_p{p}.txt',np.array(rows),fmt='%.6g',header='n bias_ch bias_chtriv bias_ertl rmse_ch rmse_chtriv rmse_ertl')
    for r in rows: print('%.3g  bias ch %+.4f triv %+.4f ertl %+.4f | rmse ch %.4f triv %.4f ertl %.4f'%tuple(r))
