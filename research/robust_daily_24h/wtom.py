import pandas as pd, numpy as np, itertools, wsearch as W, wport2 as P2
d=W.d
def tomsig(X,off,trend):
    idx=X.index; ym=idx.to_period('M'); pos_from_end=pd.Series(0,index=idx).groupby(ym).cumcount(ascending=False)+1  # 1 = last day
    s=(pos_from_end==-off).values
    if trend: c=X.close; s=s&(c>c.rolling(200).mean()).values
    return s.astype(float)
def bd(X,off,trend,tp,ex,lot,spread,slip):
    return dict(sig='pre',sigarr=tomsig(X,off,trend),dirm='long',win='once',step=1.0,stepm=1.0,ne=0,lots=[lot],tp=tp,stop=3.0,exit=ex,addm=1,spread=spread,slip=slip)
rows=[]
G=list(itertools.product([-5,-4,-3,-2,-1],[False,True],[0.3,0.5,0.8,5.0],['5day','sigoff']))
for g in G:
    out=[]
    for p in ('natural','high_first'):
        r,R=W.dcad.replay(d['^GSPC'],bd(d['^GSPC'],*g,0.14,0.40,0.10),W.vix,start='1990-01-02',end='2026-11-14',path=p); R['date']=pd.DatetimeIndex(R.date)
        out.append([W.stats(R,a,b) for a,b in W.ERAS])
    rows.append(dict(g=g,**{f'{k}_{e}':min(o[j][m] for o in out) for e,j in (('old',0),('des',1),('new',2)) for k,m in (('n',0),('win',1),('py',2),('dd',3))}))
T=pd.DataFrame(rows); pd.set_option('display.width',250)
print(T.sort_values('py_des',ascending=False).head(15).to_string())
T.to_pickle('wtom.pkl')
