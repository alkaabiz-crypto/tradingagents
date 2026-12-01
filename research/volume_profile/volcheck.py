# Real-volume check: ES futures hourly volume (Yahoo, last ~2 years) -> volume profile POC/VA vs our time-at-price profile.
import numpy as np, pandas as pd, core
X=pd.read_pickle('ES_1h.pkl').dropna(); X.index=X.index.tz_localize('UTC').tz_convert('America/New_York')
X['d']=X.index.tz_localize(None).normalize(); X['m']=X.index.hour*60+X.index.minute
R=X[(X.m>=540)&(X.m<960)&(X.index.dayofweek<5)]
def vprof(g,b=1.0,upto=None):
    lo=g.low.min(); hi=g.high.max(); bins=np.arange(np.floor(lo/b)*b,hi+b,b); v=np.zeros(len(bins))
    for _,r in g.iterrows():
        a=np.searchsorted(bins,r.low,'right')-1; z=np.searchsorted(bins,r.high,'right')-1; v[a:z+1]+=r.volume/(z-a+1)
    p=v.argmax(); s=v[p]; a=z=p; tot=v.sum()
    while s<0.7*tot:
        up=v[z+1] if z+1<len(v) else -1; dn=v[a-1] if a>0 else -1
        if up>=dn: z+=1; s+=up
        else: a-=1; s+=dn
    return bins[p]+b/2,bins[z]+b,bins[a]
rows=[]
for d,g in R.groupby('d'):
    if len(g)<6: continue
    full=vprof(g); dev=vprof(g[g.m<720])   # developing profile using bars before 12:00
    rows.append((d,*full,*dev))
V=pd.DataFrame(rows,columns=['d','poc','vah','val','dpoc','dvah','dval']).set_index('d')
V['pvah']=V.vah.shift(1); V['pval']=V.val.shift(1)
V['vbh']=np.where(V.dpoc>V.pvah,1,np.where(V.dpoc<V.pval,-1,0))
B=core.build('SPXUSD'); from core import tpo
D=B['D']; H,L=B['H'],B['L']
dev=np.array([tpo(H[i,:150],L[i,:150],B['C'][-1,-1]*0.0002)[0] for i in range(len(D))])
T=pd.DataFrame({'vbh_tpo':np.where(dev>D.pvah,1,np.where(dev<D.pval,-1,0)),'c12':B['C'][:,149],'c16':B['C'][:,-1]},index=D.index)
J=V.join(T,how='inner').dropna()
print('days overlap',len(J),'agreement of value-building label (volume vs time profile):',(J.vbh==J.vbh_tpo).mean().round(3))
for col in ['vbh','vbh_tpo']:
    for s in (1,-1):
        q=J[J[col]==s]; mv=(q.c16-q.c12)*s
        print(col,'dir',s,'days',len(q),'12:00->16:00 move in that direction: win%',(mv>0).mean().round(2),'avg pts',mv.mean().round(2))
