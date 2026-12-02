import pandas as pd, numpy as np, wsearch as W, wstage2 as S
d=W.d; MK=dict(S.OTH); MK['^GSPC']='1990-01-02'
def trades(i,m,path,start=None,placebo=None):
    X=d[m]; ratio=d['^GSPC'].close.iloc[-1]/X.close.iloc[-1]
    b=W.bdict(*W.GRID[i],X,lot=0.14*ratio,spread=0.40/ratio,slip=0.10/ratio)
    if placebo is not None: b['placebo']=placebo
    r,R=W.dcad.replay(X,b,W.vix,start=start or MK[m],end='2026-11-14',path=path); R['date']=pd.DatetimeIndex(R.date); R['mkt']=m; return R,r[1]
if __name__=='__main__':
    for i in (6402,4242,2082,5394,4246):
        print('==',W.GRID[i])
        for m in MK:
            out=[]
            for p in ('natural','low_first','high_first'):
                R,fdd=trades(i,m,p); s=[W.stats(R,a,b) for a,b in W.ERAS]; out.append((s,fdd))
            print(f"  {m:10s}", ' | '.join(f"{a}-{b[:4]}: n{min(o[0][k][0] for o in out)} w{min(o[0][k][1] for o in out)} {min(o[0][k][2] for o in out):+.0f}/yr dd{min(o[0][k][3] for o in out):.0f}" for k,(a,b) in enumerate(W.ERAS)), f"float-dd(all yrs) {max(o[1] for o in out):.0f}")
