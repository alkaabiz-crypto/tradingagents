# Run 3 round 5: (a) split exit half TP 0.3 + half TP 0.8; (d) cost x1.5 / x2; (b) frozen 3-down quick on US30 / Russell / STOXX50 daily 1990-2026 + random.
import numpy as np, pandas as pd, wmin_grid as G, wmin_union as U, wsearch as W, wport2 as P, intra, wtime, sigs
def M(tp,cs=1.0):
    out=[]
    for p in G.MK:
        old=G.MK[p]; G.MK[p]=(old[0],old[1]*cs)
        try: out.append(U.run([('downN',3)],p,tp,3.0))
        finally: G.MK[p]=old
    return pd.concat(out).sort_values('date')
def show(name,A,a):
    s=intra.st(A[['date','pnl']]); print(f'{name:22s} 1990-2011 {a[2]:+.0f}/yr dd{a[3]:.0f} w{a[1]} |',' | '.join(f'n{x[0]} w{x[1]} {x[2]:+.0f}/yr dd{x[3]:.0f}' for x in s),flush=True)
import sys
P.CP.setdefault('^RUT',0.012)
ONLY='only' in sys.argv
if not ONLY:
    h3=M(0.3).assign(pnl=lambda x:x.pnl*0.5); h8=M(0.8).assign(pnl=lambda x:x.pnl*0.5)
    d3=wtime.drun(0.3,'none').assign(pnl=lambda x:x.pnl*0.5); d8=wtime.drun(0.8,'none').assign(pnl=lambda x:x.pnl*0.5)
    show('split 0.3/0.8',pd.concat([h3,h8]).sort_values('date'),W.stats(pd.concat([d3,d8]).sort_values('date'),'1990-01-01','2012-01-01'))
    for tp in (0.3,0.4):
        for cs in (1.0,1.5,2.0): show(f'TP{tp} cost x{cs}',M(tp,cs),(0,0,0,0))
for m in (('^RUT','^STOXX50E') if ONLY else ('^DJI','^RUT','^STOXX50E')):
    X=W.d[m]; D=X.rename(columns=str.title)
    for tp in (0.3,0.4):
        def tr(placebo=None):
            s=sigs.make(('downN',3),D,None)
            if placebo is not None:
                up=(D.Close>D.Close.rolling(200).mean()).values; rng=np.random.default_rng(placebo); k=int(s.sum()); s=np.zeros(len(s)); s[rng.choice(np.where(up)[0],k,replace=False)]=1
            px=X.close.iloc[-1]; lot=1000/px; cost=P.CP[m]/100*px
            b=dict(sig='pre',sigarr=s,dirm='long',win='once',step=1.0,stepm=1.0,ne=0,lots=[lot],tp=tp,stop=3.0,exit='none',addm=1,spread=cost*0.75,slip=cost*0.25)
            r,R=W.dcad.replay(X,b,W.vix,start=P.ST.get(m,'1990-01-02'),end='2027-01-01',path='high_first'); return R
        R=tr(); rs=[tr(k) for k in range(10)]
        o=[]
        for a,b in (('1990','2012'),('2012','2024'),('2024','2027')):
            st=W.stats(R,a+'-01-01',b+'-01-01'); rr=np.median([W.stats(x,a+'-01-01',b+'-01-01')[2] for x in rs]); o.append(f'{a}: {st[2]:+.0f}/yr dd{st[3]:.0f} w{st[1]} (rnd {rr:+.0f})')
        print(m,tp,' | '.join(o),flush=True)
