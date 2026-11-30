import pandas as pd, numpy as np, sys
d=pd.concat([pd.read_csv(f) for f in sys.argv[1:]])
p=d.p_placebo.clip(lower=1/301).values; o=np.argsort(p); m=len(p); bh=np.zeros(m,bool)
ok=[p[o[i]]<=(i+1)/m*0.10 for i in range(m)]; kmax=max([i for i in range(m) if ok[i]],default=-1); bh[o[:kmax+1]]=True; d['bh']=bh
d['allpos']=(d.y1219>0)&(d.y2026>0)&(d.pre24>0)&(d.post24>0)
cols=['mkt','ev','entry','exit','side','n','total','per_yr','win','t','p_placebo','bh','y1219','y2026','pre24','post24','drop','x2']
print('combos',len(d),'BH sig',int(bh.sum()))
pas=d[d.allpos&(d['t']>=2)&(d.x2>0)&(d['drop']>=-300)]
print('PASS basic bars:',len(pas)); print(pas.sort_values('t',ascending=False)[cols].head(20).to_string())
print('\nSELL best by t:'); print(d[d.side=='SELL'].sort_values('t',ascending=False)[cols].head(12).to_string())
