"""Robust 10-day %R dip bots (Dec 2 2026, research/robust_daily_24h/README.md). SHADOW paper, tradingagents only.
Rule (same on every index): index above its 200-day average AND close in the bottom 20% of its 10-day high-low range (%R10 < -80)
-> buy ONE order at the cash close. Take profit +0.8 ATR14, stop -3 ATR14 (ATR fixed at entry), or sell at the close of the
first day that closes above the prior day's high. No adds. Daily bars from Yahoo (official cash closes, exchange-local dates).
Size: ~US$1,000 notional per trade (= 0.14 lot US500); costs = assumed Exness Standard spread as % of price.
Within a day: if both stop and target are touched, the stop is assumed first (pessimistic). Run weekdays after 21:00 UTC.
Dec 1 minute-data check (histdata CFD 1-min, DST-fixed): US500 +$24/yr and USTEC +$42/yr 2012-23 hold up; GER40, UK100, JP225,
AUS200 and HK50 show ~0 edge (FR40 +$37/yr) when traded on CFD minute prices, so only the US indices count as passes."""
import json, os, urllib.request, urllib.parse, numpy as np, pandas as pd
HERE=os.path.dirname(os.path.abspath(__file__)); START=os.environ.get('RD_START','2026-12-02'); KILL=-300.0; PLAN_KILL=-700.0
MK={'US500':('^GSPC',0.50/7300),'USTEC':('^NDX',1.42/25000),'US30':('^DJI',3.0/47000),'DE30 (GER40)':('^GDAXI',2.0/24000),'UK100':('^FTSE',1.5/9700),
    'JP225':('^N225',12/50000),'FR40':('^FCHI',1.8/8000),'AUS200':('^AXJO',2.0/8700),'HK50':('^HSI',9/26000),'STOXX50':('^STOXX50E',2.5/5700)}
NOTIONAL=1000.0; TP=0.8; SL=3.0
def yahoo(sym):
    u=f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?interval=1d&range=2y"
    r=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=60))["chart"]["result"][0]
    q=r["indicators"]["quote"][0]; idx=pd.to_datetime(np.array(r["timestamp"])+r['meta'].get('gmtoffset',0),unit='s').normalize()
    D=pd.DataFrame({k:q[k] for k in ("high","low","close")},index=idx).dropna(); return D[~D.index.duplicated(keep='last')]
def bot(name,sym,costp,rule='wr10'):
    D=yahoo(sym); h,l,c=D.high,D.low,D.close
    if (pd.Timestamp.now('UTC').tz_localize(None).normalize()==D.index[-1]) and pd.Timestamp.now('UTC').hour<22 and sym in ('^GSPC','^NDX','^DJI'): D=D.iloc[:-1]; h,l,c=D.high,D.low,D.close  # unfinished US day
    atr=pd.concat([h-l,(h-c.shift()).abs(),(l-c.shift()).abs()],axis=1).max(axis=1).rolling(14).mean()
    up=c>c.rolling(200).mean(); hh=h.rolling(10).max(); ll=l.rolling(10).min(); wr=(hh-c)/(hh-ll).replace(0,np.nan)*-100
    sig=(wr<-80)&up
    tpm=0.3 if rule=='down3q' else TP
    if rule in ('down3','down3q'): dn=(c<c.shift()); sig=dn&dn.shift(1,fill_value=False)&dn.shift(2,fill_value=False)&up   # 3 down closes in a row, above 200-day
    trades=[]; pos=None
    for i in range(len(D)):
        d=D.index[i]
        if d<pd.Timestamp(START): continue
        if pos:
            ent,a,qty,d0=pos; cost=costp*c.iloc[i]
            if l.iloc[i]<=ent-SL*a: px=ent-SL*a; why='stop'
            elif h.iloc[i]>=ent+tpm*a: px=ent+tpm*a; why='target'
            elif rule=='wr10' and c.iloc[i]>h.iloc[i-1]: px=c.iloc[i]; why='close above prior high'
            else: px=None
            if px is not None:
                trades.append(dict(opened=str(d0.date()),closed=str(d.date()),why=why,pnl=round(qty*(px-ent)-qty*cost,2))); pos=None; continue
        if not pos and sig.iloc[i]:
            qty=NOTIONAL/c.iloc[i]; pos=(c.iloc[i]+costp*c.iloc[i]*0.0,atr.iloc[i],qty,d)   # full round-trip cost charged at exit
    fl=0.0
    if pos: fl=round(pos[2]*(c.iloc[-1]-pos[0])-pos[2]*costp*c.iloc[-1],2)
    real=round(sum(t['pnl'] for t in trades),2)
    return dict(bot=name,symbol=sym,trades=trades,realized=real,open_basket=bool(pos),total_incl_open=round(real+fl,2),wins=int(sum(t['pnl']>0 for t in trades)),
                last_session=str(D.index[-1].date()),last_signal='BUY at close' if bool(sig.iloc[-1]) and not pos else ('holding' if pos else 'none'),killed=bool(real+fl<=KILL))
if __name__=='__main__':
    res=[]
    for n,(s,cp) in MK.items():
        try: res.append(bot(n,s,cp))
        except Exception as e: res.append(dict(bot=n,symbol=s,error=str(e)))
    # Dec 1 rule 2 (minute-data pass on 8 indices): 3 down closes above the 200-day -> buy 1 order at close; TP +0.8 ATR, stop -3 ATR, nothing else.
    # Minute CFD test 2012-23 +$151/yr drop $288 win 84%; 2024+ +$404/yr drop $167 win 88%; beats 10/10 random-day runs.
    res3=[]
    for n in ('US500','USTEC','DE30 (GER40)','UK100','JP225','FR40','AUS200','HK50'):
        s_,cp=MK[n]
        try: x=bot(n,s_,cp,rule='down3')
        except Exception as e: x=dict(bot=n,symbol=s_,error=str(e))
        x['rule']='down3'; res3.append(x)
    # Dec 1 quick version (Hazza style): same 3-down signal, TP +0.3 ATR, stop -3 ATR. Minute CFD 8 indices: 2012-19 +$68/yr win 93% dd $312;
    # 2020-23 +$96 win 94% dd $84; 2024+ +$164 win 94% dd $130; 1990-2011 daily +$60/yr win 92% dd $350. Beats random 27/30 era-seeds.
    resq=[]
    for n in ('US500','USTEC','DE30 (GER40)','UK100','JP225','FR40','AUS200','HK50'):
        s_,cp=MK[n]
        try: x=bot(n,s_,cp,rule='down3q')
        except Exception as e: x=dict(bot=n,symbol=s_,error=str(e))
        x['rule']='down3q'; resq.append(x)
    json.dump(dict(start=START,plan_total=round(sum(x.get('total_incl_open',0) for x in resq),2),plan_kill=PLAN_KILL,bots=resq),open(os.path.join(HERE,'ledger_down3_quick.json'),'w'),indent=1)
    json.dump(dict(start=START,plan_total=round(sum(x.get('total_incl_open',0) for x in res3),2),plan_kill=PLAN_KILL,bots=res3),open(os.path.join(HERE,'ledger_down3.json'),'w'),indent=1)
    tot=round(sum(x.get('total_incl_open',0) for x in res),2)
    json.dump(dict(start=START,rule=__doc__,plan_total=tot,plan_kill=PLAN_KILL,killed=bool(tot<=PLAN_KILL),bots=res),open(os.path.join(HERE,'ledger.json'),'w'),indent=1)
    PG=os.path.join(os.path.dirname(HERE),'paper_groups'); os.makedirs(PG,exist_ok=True); now=pd.Timestamp.now('UTC').strftime('%Y-%m-%d %H:%M')
    rows=[{'name':'RD %R10 dip '+x['bot'],'market':x['bot'],'size':'~$1,000 notional','status':'Stopped' if x.get('killed') else ('Shadow' if x['bot'] in ('US500','USTEC','US30') else 'Shadow (weak in minute test)'),
           'today':x.get('last_signal','no data'),'open':'Open' if x.get('open_basket') else 'Flat','trades':len(x.get('trades',[])),'won':x.get('wins',0),
           'pnl_usd':x.get('total_incl_open',0.0),'drawdown_usd':0.0,'kill_usd':KILL} for x in res]
    rows+=[{'name':'RD 3-down '+x['bot'],'market':x['bot'],'size':'~$1,000 notional','status':'Stopped' if x.get('killed') else 'Shadow (minute-tested, 8 indices)',
           'today':x.get('last_signal','no data'),'open':'Open' if x.get('open_basket') else 'Flat','trades':len(x.get('trades',[])),'won':x.get('wins',0),
           'pnl_usd':x.get('total_incl_open',0.0),'drawdown_usd':0.0,'kill_usd':KILL} for x in res3]
    rows+=[{'name':'RD 3-down quick '+x['bot'],'market':x['bot'],'size':'~$1,000 notional','status':'Stopped' if x.get('killed') else 'Shadow (minute-tested, 8 indices, ~93% wins)',
           'today':x.get('last_signal','no data'),'open':'Open' if x.get('open_basket') else 'Flat','trades':len(x.get('trades',[])),'won':x.get('wins',0),
           'pnl_usd':x.get('total_incl_open',0.0),'drawdown_usd':0.0,'kill_usd':KILL} for x in resq]
    json.dump({'group':'Robust %R10 dip (10 indices)','updated_utc':now,'bots':rows},open(os.path.join(PG,'robust_dip.json'),'w'),indent=1)
    print(json.dumps(dict(plan_total=tot,bots=[(x['bot'],x.get('last_signal'),x.get('error')) for x in res])))
