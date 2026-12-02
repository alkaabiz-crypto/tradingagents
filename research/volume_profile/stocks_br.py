# Dip-signal entries with bracket exits on 40 large US stocks (daily bars, conservative stop-first inside a day).
# Discovery on stocks 1-20, unseen validation on stocks 21-40, plus pre-2024 / 2024+ split. Cost 0.12% round trip.
import numpy as np, pandas as pd, numba as nb
S=pd.read_pickle('stocks.pkl'); V=pd.read_pickle('vix.pkl').close; V.index=V.index.normalize(); V=V[~V.index.duplicated()]
@nb.njit(cache=True)
def br(o,h,l,c,ent,stop,tgt,maxd):
    n=len(ent); pnl=np.zeros(n)
    for i in range(n):
        d=ent[i]; px=c[d]; s=px-stop[i]; t=px+tgt[i]; done=False
        for k in range(d+1,min(len(c),d+1+maxd)):
            if o[k]<=s: pnl[i]=(o[k]-px)/px; done=True; break
            if o[k]>=t: pnl[i]=(o[k]-px)/px; done=True; break
            if l[k]<=s: pnl[i]=(s-px)/px; done=True; break
            if h[k]>=t: pnl[i]=(t-px)/px; done=True; break
        if not done:
            k=min(len(c)-1,d+maxd); pnl[i]=(c[k]-px)/px
        pnl[i]-=0.0012
    return pnl
rows=[]
names=list(S)
for si,s in enumerate(names):
    X=S[s]; o,h,l,c=[X[k].values.astype(np.float64) for k in ['open','high','low','close']]
    atr=pd.Series(h-l).rolling(14).mean().values; ibs=(c-l)/np.maximum(h-l,1e-9)
    d=np.diff(c,prepend=c[0]); up=pd.Series(np.clip(d,0,None)).ewm(alpha=0.5,adjust=False).mean(); dn=pd.Series(np.clip(-d,0,None)).ewm(alpha=0.5,adjust=False).mean(); rsi2=(100-100/(1+up/np.maximum(dn,1e-9))).values
    up200=c>pd.Series(c).rolling(200).mean().values; vix=V.reindex(X.index,method='ffill').values
    hh=pd.Series(h).rolling(5).max().values; ll=pd.Series(l).rolling(5).min().values; wr=-100*(hh-c)/np.maximum(hh-ll,1e-9)
    sig={'ibs20':ibs<0.2,'ibs10':ibs<0.1,'rsi2_10':rsi2<10,'rsi2_5':rsi2<5,'low10':c<=pd.Series(c).rolling(10).min().values,'wr90':wr<-90,
         'down3':(d<0)&(np.roll(d,1)<0)&(np.roll(d,2)<0)}
    yr=X.index.year.values
    for nm,m in sig.items():
        for flt,fm in {'none':np.ones(len(c),bool),'up200':up200,'up200+calm':up200&(vix<20)}.items():
            ent=np.flatnonzero(m&fm&np.isfinite(atr)&(np.arange(len(c))<len(c)-1))
            if len(ent)<20: continue
            for st in (0.5,1.0,1.5,2.0):
                for R in (0.5,1.0,1.5):
                    for md in (3,5,10):
                        p=br(o,h,l,c,ent.astype(np.int64),atr[ent]*st,atr[ent]*st*R,md)
                        for per,mm in (('pre',yr[ent]<2024),('post',yr[ent]>=2024)):
                            rows.append((s,si<20,nm,flt,st,R,md,per,mm.sum(),(p[mm]>0).sum(),p[mm].sum()))
D=pd.DataFrame(rows,columns=['stock','discover','sig','flt','stop','R','maxd','per','n','wins','ret'])
G=D.groupby(['discover','sig','flt','stop','R','maxd','per'])[['n','wins','ret']].sum().reset_index()
G['wr']=G.wins/G.n; G['avg']=G.ret/G.n
P=G.pivot_table(index=['sig','flt','stop','R','maxd'],columns=['discover','per'],values=['wr','avg','n'])
P.columns=[f'{a}_{"disc" if b else "unseen"}_{c}' for a,b,c in P.columns]
P['wr_min']=P[[c for c in P.columns if c.startswith('wr_')]].min(axis=1); P['avg_min']=P[[c for c in P.columns if c.startswith('avg_')]].min(axis=1)
P.to_pickle('stocks_br.pkl'); pd.set_option('display.width',260)
for R in (1.0,1.5):
    q=P[(P.index.get_level_values('R')==R)&(P.avg_min>0)].sort_values('wr_min',ascending=False)
    print('R',R,len(q)); print(q.head(10).round(3)[['n_disc_pre','wr_disc_pre','wr_disc_post','wr_unseen_pre','wr_unseen_post','avg_unseen_post','wr_min','avg_min']].to_string())
