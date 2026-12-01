import pandas as pd, numpy as np, glob, validate
from math import comb, lgamma, log, exp
def lbsf(k,n,p):  # log10 of P(X>=k)
    s=0.0; terms=[lgamma(n+1)-lgamma(i+1)-lgamma(n-i+1)+i*log(p)+(n-i)*log(1-p) for i in range(k,n+1)]
    m=max(terms); return (m+log(sum(exp(t-m) for t in terms)))/log(10)
R=pd.concat([pd.read_pickle(f) for f in glob.glob('res2_*.pkl')])
R['n']=R.n_pre+R.n_post; R['wr']=(R.wr_pre*R.n_pre+R.wr_post*R.n_post)/R.n
R['avg_min']=R[['avg_pre','avg_post','avg_a','avg_b']].min(axis=1)
q=R[(R.n>=80)&(R.avg_min>0)&(R[['wr_pre','wr_post','wr_a','wr_b']].min(axis=1)>=0.6)].copy()
print('candidates',len(q),'of',len(R),flush=True)
base={}
out=[]
for i,r in q.iterrows():
    key=(r.mkt,r.setup,r.dir,r.stop,r.tgt)
    if key not in base:
        g=validate.trades(r.mkt,r.setup,r.dir,r.stop,r.tgt,'all','all'); base[key]=(g.pnl_pts>0).mean()
    b=base[key]; k=int(round(r.wr*r.n)); out.append((b,lbsf(k,int(r.n),b)))
q['base']=[o[0] for o in out]; q['log10p']=[o[1] for o in out]
q['bonf_log10p']=q.log10p+np.log10(len(R)*2)   # x2: the earlier (look-ahead) run also counted as tests
q.sort_values('log10p').to_pickle('ranked.pkl')
pd.set_option('display.width',260)
print(q.sort_values('log10p').head(25)[['mkt','setup','dir','stop','tgt','f1','f2','n','wr','base','wr_pre','wr_post','wr_a','wr_b','avg_min','stop_pts','log10p','bonf_log10p']].round(2).to_string())
