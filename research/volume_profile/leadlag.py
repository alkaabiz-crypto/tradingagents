# Cross-market lead-lag: does market A's last k-min move predict market B's next m-min move? (DST-safe UTC minute data)
import pandas as pd, numpy as np
P={p:pd.read_pickle(f'{p}.pkl').c for p in ['SPXUSD','NSXUSD','XAUUSD','EURUSD','USDJPY','BCOUSD','GBPUSD']}
P['BTC']=pd.read_pickle('BTC.pkl').c
df=pd.DataFrame(P).resample('5min').last().ffill(limit=2)
r=np.log(df).diff()
out=[]
for a in df:
    for b in df:
        if a==b: continue
        for m in (1,3,6):   # next 5,15,30 min of B
            fut=np.log(df[b]).shift(-m)-np.log(df[b])
            x=r[a]; z=pd.concat([x,fut,r[b]],axis=1).dropna(); z.columns=['x','y','own']
            z=z[(z.x!=0)]
            c=z.x.corr(z.y); big=z[np.abs(z.x)>z.x.abs().quantile(0.99)]
            hit=(np.sign(big.x)==np.sign(big.y)).mean()
            out.append((a,b,m*5,len(z),round(c,4),round(hit,3),len(big)))
O=pd.DataFrame(out,columns=['lead','follow','next_min','n','corr','hit_after_big_moves','n_big']).sort_values('corr',key=abs,ascending=False)
print(O.head(20).to_string())
