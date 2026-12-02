import pandas as pd, dcad, guard as G, itertools
d=G.d; vix=G.vix
def run(bots,mods,mk,path,start='1990-01-02',lotfn=None,cs=1.0):
    out=[]
    for code in bots:
        b=dict(dcad.B6[code]); b.update(mods); X=mk[b['mkt']]; lm=1.0
        if b.get('ne',1)==0: b['lots']=b['lots'][:1]
        if lotfn: lm,b['spmult']=lotfn(b)
        r,R=dcad.replay(X,b,vix,lotmult=lm,start=start,end='2026-11-14',path=path,cs=cs)
        R['date']=pd.DatetimeIndex(R.date); out.append(R.assign(bot=code))
    return pd.concat(out).sort_values('date')
home={'SPX':d['^GSPC'],'NDX':d['^NDX']}
if __name__=="__main__":
  rows=[]
  for stop,ne in itertools.product([1.0,1.5,2.0,3.0],[None,0]):
      mods={'stop':stop}; 
      if ne==0: mods['ne']=0
      for p in ('natural','low_first','high_first'):
          P=run('IWD',mods,home,p,start='2012-01-03'); s=G.st(P,'2012-01-01','2024-01-01')
          rows.append(dict(stop=stop,ne=ne,path=p,**s))
  R=pd.DataFrame(rows); print(R.to_string())
