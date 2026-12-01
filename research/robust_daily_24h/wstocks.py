import pandas as pd, numpy as np, wsearch as W, sys
from multiprocessing import Pool
S=pd.read_pickle('stocks_long.pkl'); i=int(sys.argv[1]) if len(sys.argv)>1 else 4242
def run(t,placebo=None):
    X=S[t]; px=X.close.iloc[-1]; lot=1000/px; st=max(pd.Timestamp('1990-01-02'),X.index[0]+pd.Timedelta(days=400))
    b=W.bdict(*W.GRID[i],X,lot=lot,spread=px*0.0007,slip=px*0.0003)
    if placebo is not None: b['placebo']=placebo
    out=[]
    for p in ('natural','high_first'):
        r,R=W.dcad.replay(X,b,W.vix,start=str(st.date()),end='2026-11-14',path=p); R['date']=pd.DatetimeIndex(R.date); out.append(R)
    return out
def job(t):
    R=run(t); P=[run(t,placebo=s)[0] for s in range(5)]
    st=lambda R,a,b: W.stats(R,a,b)
    return t,dict(eras=[[st(r,a,b) for a,b in W.ERAS] for r in R],plc=[[st(r,a,b)[2] for a,b in W.ERAS] for r in P],bigjump=float(S[t].close.pct_change().abs().max()))
if __name__=='__main__':
    with Pool(4) as pool: res=dict(pool.map(job,list(S)))
    pd.to_pickle(res,f'wstocks_{i}.pkl')
    rows=[]
    for t,o in res.items():
        e=o['eras']; pl=np.median(np.array(o['plc']),0)
        rows.append(dict(t=t,old=min(x[0][2] for x in e),des=min(x[1][2] for x in e),new=min(x[2][2] for x in e),dd=min(min(y[3] for y in x) for x in e),
                         win=e[0][1][1],pl_old=pl[0],pl_des=pl[1],pl_new=pl[2],jump=round(o['bigjump'],2)))
    T=pd.DataFrame(rows).set_index('t'); pd.set_option('display.width',200)
    print(T.round(1).to_string())
    for e in ('old','des','new'):
        v=T[T[e]!=0]; print(e,'stocks positive',(v[e]>0).mean().round(2),'| random positive',(v['pl_'+e]>0).mean().round(2),'| real beats random',(v[e]>v['pl_'+e]).mean().round(2),'| median $/yr',v[e].median(),'random',v['pl_'+e].median())
    print('drop <= 300 share',(T.dd>=-300).mean().round(2))
