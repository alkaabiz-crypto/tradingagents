import pandas as pd, numpy as np, wsearch as W, wstage2 as S, sys
d=W.d
# assumed Exness Standard spread as % of price (conservative), vs US500 0.40+0.10 slip on ~7300
CP={'^GSPC':0.0050/7300*100*1, '^NDX':1.42/25000*100, '^DJI':3.0/47000*100, '^GDAXI':2.0/24000*100, '^FTSE':1.5/9700*100,
    '^N225':12/50000*100, '^FCHI':1.8/8000*100, '^AXJO':2.0/8700*100, '^HSI':9/26000*100, '^STOXX50E':2.5/5700*100}
CP['^GSPC']=0.50/7300*100
ST=dict(S.OTH); ST['^GSPC']='1990-01-02'; ST.pop('^RUT')
def trades(i,m,path,placebo=None,mult=1.0):
    X=d[m]; px=X.close.iloc[-1]; lot=0.14*d['^GSPC'].close.iloc[-1]/px
    cost=CP[m]/100*px*mult; b=W.bdict(*W.GRID[i],X,lot=lot,spread=cost*0.75,slip=cost*0.25)
    if placebo is not None: b['placebo']=placebo
    r,R=W.dcad.replay(X,b,W.vix,start=ST[m],end='2026-11-14',path=path); R['date']=pd.DatetimeIndex(R.date); R['mkt']=m; return R
def port(i,path,placebo=None,mult=1.0,mk=None):
    return pd.concat([trades(i,m,path,placebo,mult) for m in (mk or ST)]).sort_values('date')
if __name__=='__main__':
    i=int(sys.argv[1]) if len(sys.argv)>1 else 4242; print(W.GRID[i])
    for mult in (1.0,2.0):
        for p in ('natural','low_first','high_first'):
            P=port(i,p,mult=mult); s=[W.stats(P,a,b) for a,b in W.ERAS]; y=P.groupby(P.date.dt.year).pnl.sum()
            print(f' cost x{mult} {p}:',s,'losing yrs',(y<0).sum(),'/',len(y),'2008',round(y.get(2008,0)),'2022',round(y.get(2022,0)))
            if p=='natural' and mult==1: print('   yrs',y.round().astype(int).to_dict())
    pl=[]
    for sd in range(20):
        P=port(i,'natural',placebo=sd); pl.append([W.stats(P,a,b)[2] for a,b in W.ERAS])
    P=port(i,'natural'); real=[W.stats(P,a,b)[2] for a,b in W.ERAS]; pl=np.array(pl)
    print(' random days: per-yr medians',np.median(pl,0),'real',real,'real beats random share',(pl<np.array(real)).mean(0))
