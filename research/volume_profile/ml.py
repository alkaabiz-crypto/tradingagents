# Walk-forward machine-learning filter: can ANY combination of profile / news / IBS / VIX / order-flow-proxy features
# pick out a subset of big-bracket trades that wins >=90% OUT OF SAMPLE? (train on past years only, test next year)
import numpy as np, pandas as pd, sys, core, setups, lightgbm as lgb, warnings; warnings.filterwarnings('ignore')
def cfeat(B,E):
    H,L,C,O,D=B['H'],B['L'],B['C'],B['O'],B['D']; d=E.d.values; k=E.k.values; dr=E.dir.values; px=E.px.values; ib=E.ib.values
    atr=D.atr.values[d]; n=len(E); X={}
    for c in ['ibs_p','vix','vixchg','vix10','gap','ret_p','ret5','dow']: X[c]=D[c].values[d].astype(float)
    for c in ['up50','up200','fomc','pre_fomc','post_fomc','me','nr7','wide_p']: X[c]=D[c].values[d].astype(float)
    X['dir']=dr; X['k']=k; X['setup']=pd.Categorical(E.setup).codes
    for c in ['ppoc','pvah','pval','ph','pl','pc']: X['px_'+c]=dr*(px-D[c].values[d])/atr
    X['o_vah']=(D.o.values[d]-D.pvah.values[d])/atr; X['o_val']=(D.o.values[d]-D.pval.values[d])/atr
    X['vaw']=(D.pvah.values[d]-D.pval.values[d])/atr; X['prng']=(D.ph.values[d]-D.pl.values[d])/atr
    dl=np.zeros(n); tw=np.zeros(n); rs=np.zeros(n); mom=np.zeros(n); pos=np.zeros(n); ab=np.zeros(n)
    cs=np.cumsum(C,1)/np.arange(1,C.shape[1]+1)
    for i in range(n):
        b=k[i]+1-ib[i]; a=max(0,b-30)
        if b<=0: continue
        h=H[d[i],a:b]; l=L[d[i],a:b]; c=C[d[i],a:b]
        clv=((c-l)-(h-c))/np.maximum(h-l,1e-9); dl[i]=dr[i]*clv.mean()
        tw[i]=dr[i]*(px[i]-cs[d[i],b-1])/atr[i]; hh=H[d[i],:b].max(); ll=L[d[i],:b].min(); rs[i]=(hh-ll)/atr[i]
        pos[i]=(px[i]-ll)/max(hh-ll,1e-9) if dr[i]>0 else (hh-px[i])/max(hh-ll,1e-9)
        mom[i]=dr[i]*(c[-1]-c[0])/atr[i]; rr=h-l; ab[i]=rr[-1]/max(rr.mean(),1e-9)*np.sign(clv[-1]*dr[i])
    X.update(of_delta=dl,twap=tw,rng_sofar=rs,mom30=mom,pos_in_range=pos,absorb=ab)
    return pd.DataFrame(X)
def run(p,brackets=((0.2,1.5),(0.3,1.0),(0.5,1.0),(0.15,1.0))):
    B=core.build(p); E=setups.gen(B); D=B['D']; E=E[np.isfinite(D.atr.values[E.d.values])].reset_index(drop=True)
    X=cfeat(B,E); yr=D.index.year.values[E.d.values]; cst=sum(core.COST[p][:2]); out=[]
    for s,r in brackets:
        atr=D.atr.values[E.d.values]
        pnl,o,kx=core.sim(B['H'],B['L'],B['C'],E.d.values.astype(np.int64),E.k.values.astype(np.int64),E.dir.values.astype(np.int64),E.px.values.astype(float),atr*s,atr*s*r,B['nt']-1,cst,E.ib.values.astype(np.int64))
        y=(pnl>0).astype(int); pr=np.full(len(E),np.nan)
        for ty in range(max(2016,int(yr.min())+2),2027):
            tr=yr<ty; te=yr==ty
            m=lgb.LGBMClassifier(n_estimators=300,learning_rate=0.03,num_leaves=15,min_child_samples=200,subsample=0.8,subsample_freq=1,colsample_bytree=0.7,verbose=-1)
            m.fit(X[tr],y[tr]); pr[te]=m.predict_proba(X[te])[:,1]
        T=pd.DataFrame({'d':E.d.values,'yr':yr,'pr':pr,'win':y,'pnl':pnl}).dropna()
        T=T.sort_values('pr',ascending=False).drop_duplicates('d')   # one trade per day: the model's best pick
        for q in (0.5,0.8,0.9,0.95,0.99):
            thr=T.pr.quantile(q); S=T[T.pr>=thr]
            out.append((p,s,r,q,len(S),S.win.mean(),S.pnl.mean(),S[S.yr<2020].win.mean(),S[S.yr>=2020].win.mean(),S[S.yr>=2024].win.mean(),T.win.mean()))
        print(p,s,r,'done',flush=True)
    R=pd.DataFrame(out,columns=['mkt','stop_atr','R','pr_quantile','n','win_oos','avg_pnl_pts','win_2016_19','win_2020_26','win_2024_26','base_win'])
    R.to_pickle(f'ml_{p}.pkl'); print(R.round(3).to_string(),flush=True)
if __name__=='__main__':
    for p in sys.argv[1:]: run(p)
