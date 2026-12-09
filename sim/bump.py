import numpy as np
from multiprocessing import Pool
from hll_sim import regs,ch,ertl
def run(a):
    n,p,T,s=a; rng=np.random.default_rng(s); o=[]
    for _ in range(T):
        r=regs(n,p,rng); o.append((ch(r,p,False),ertl(r,p)))
    e=np.array(o)/n-1; return n/(1<<p),e.mean(0),np.sqrt((e**2).mean(0))
for p,T in [(12,2000),(14,800),(16,300),(20,60)]:
    m=1<<p; xs=np.linspace(1.5,6,19)
    with Pool(8) as P: res=P.map(run,[(int(x*m),p,T,int(x*1000)+p) for x in xs])
    worst=max(res,key=lambda t:t[2][0]/t[2][1])
    print(f"p={p}: worst at n/m={worst[0]:.2f}: bias triv {worst[1][0]:+.4f} ertl {worst[1][1]:+.4f}; rmse triv {worst[2][0]:.4f} ertl {worst[2][1]:.4f} ratio {worst[2][0]/worst[2][1]:.2f}")
    print('   ', ' '.join(f"{t[0]:.2f}:{t[2][0]/t[2][1]:.2f}" for t in res))
