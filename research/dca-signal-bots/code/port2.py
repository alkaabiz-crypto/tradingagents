import lib,lib2,numpy as np,pandas as pd,itertools
from eng3 import run3
from brainlab import wr_sig
BOTS=[('A %R2-80 calm','SPXUSD',('wr2','both','once',.15,1.0,2,1.5,.5,3.0,'sigoff',0),('wr',2,80),'calm'),
      ('B %R2-80 calm 5d','SPXUSD',('wr2','both','once',.6,1.5,1,2.0,.5,3.0,'5day',0),('wr',2,80),'calm'),
      ('U USTEC %R5-90','NSXUSD',('wr2','long','day',.6,1.0,1,2.0,.3,1.5,'none',1),('wr',5,90),'calm'),
      ('I IBS long','SPXUSD',('ibs','long','once',.25,1.5,2,1.0,.5,0.0,'sigoff',0),('ibs',),'none'),
      ('T IBS<0.1 day','SPXUSD',('ibs10','long','day',.4,1.0,1,2.0,.5,3.0,'5day',1),('ibs10',),'none'),
      ('W Turnaround Tue','SPXUSD',('turn_tue','long','day',.6,1.0,1,2.0,.5,3.0,'5day',1),('turn_tue',),'none'),
      ('D 2-signal dip','SPXUSD',('dip2','both','once',.4,1.5,1,2.0,.5,0.0,'sigoff',1),('dip2',),'calm'),
      ('L 5-day low','SPXUSD',('low5','both','once',.25,1.0,1,1.5,.3,0.0,'5day',1),('low5',),'none')]
cur={}; real={}
for name,p,cfg,sg,filt in BOTS:
    lib2.init(p); M=lib.M
    base=wr_sig(sg[1],sg[2],M) if sg[0]=='wr' else lib.daily(sg[0]).astype(float)
    s,allow,eL,eS,mh=lib.arrays(cfg,lib2.dsig(cfg[0],filt,base)); sp,sl,cs,L0=lib.COST[p]
    eqp=np.full(len(s),np.nan); rec=np.zeros((20000,4)); z=np.zeros(len(s),bool)
    r=run3(M['o'],M['h'],M['l'],M['c'],s,allow,M['trend'],eL,eS,M['atr'],lib.idx('2012-01-01'),len(s),cfg[3],cfg[4],lib.lots(cfg[5],cfg[6]),cfg[5],cfg[7],cfg[8],mh,cs,sp,sl,3000.0,rec,M['scl'],cfg[10],0.0,0.0,0.0,z,z,eqp)
    rl=np.zeros(len(s))
    for x in rec[:r[6]]: rl[int(x[1]):]+=x[2]
    e=np.where(np.isnan(eqp),rl,eqp); idx=pd.to_datetime(M['t'],unit='m')
    cur[name]=pd.Series(e,index=idx).resample('15min').min().ffill()
    real[name]=pd.Series(rec[:r[6],2],index=idx[rec[:r[6],1].astype(int)]).resample('D').sum()
    print(name,'total',round(r[0]),'drop',round(r[1]),flush=True)
C=pd.DataFrame(cur).ffill().fillna(0); R=pd.DataFrame(real).fillna(0)
print('daily corr\n',R.corr().round(2).to_string())
out=[]
for k in range(1,len(BOTS)+1):
    for combo in itertools.combinations(list(cur),k):
        c=C[list(combo)].sum(axis=1); dd=(c.cummax()-c).max(); yy=R[list(combo)].sum(axis=1); yy=yy.groupby(yy.index.year).sum()
        out.append(dict(combo=' + '.join(x.split()[0] for x in combo),drop=round(dd),post_drop=round((c['2024':].cummax()-c['2024':]).max()),
                        y24=round(yy.get(2024,0)),y25=round(yy.get(2025,0)),y26=round(yy.get(2026,0)),avg1223=round(yy.loc[2012:2023].mean()),neg_years=int((yy<0).sum())))
O=pd.DataFrame(out); O['since24']=O.y24+O.y25+O.y26
print(O[O['drop']<=300].sort_values('since24',ascending=False).head(15).to_string()); print(O[O['drop']<=600].sort_values('since24',ascending=False).head(8).to_string()); O.to_csv('res/port2.csv',index=False)
