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
    D=pd.DataFrame({k:q[k] for k in ("open","high","low","close")},index=idx).dropna(); return D[~D.index.duplicated(keep='last')]   # round 29: open kept for gap fills
GAPFILL=os.environ.get('RD_GAPFILL','1')=='1'
DECPX=os.environ.get('RD_DECPX','1')=='1'
import sys as _s; _s.path.insert(0,HERE)
from dec5m import dec_prices, DEC
def bot(name,sym,costp,rule='wr10',notional=None):
    D=yahoo(sym); h,l,c=D.high,D.low,D.close
    if (pd.Timestamp.now('UTC').tz_localize(None).normalize()==D.index[-1]) and pd.Timestamp.now('UTC').hour<22 and sym in ('^GSPC','^NDX','^DJI'): D=D.iloc[:-1]; h,l,c=D.high,D.low,D.close  # unfinished US day
    if DECPX and sym in DEC:   # round 30 parity: decide/enter on the index price at the backtest/EA decision time (Yahoo 5-min, last ~60 days); older days keep the official close
        try:
            dp,endt,_=dec_prices(sym); now=pd.Timestamp.now('UTC')
            if len(endt) and endt.iloc[-1]>now: dp=dp.iloc[:-1]
            D=D.copy(); com=D.index.intersection(dp.index); D.loc[com,'close']=dp.loc[com]
            if len(dp): D=D[D.index<=dp.index[-1]]
            h,l,c=D.high,D.low,D.close
        except Exception as e: print('decision-time prices missing',sym,e)
    atr=pd.concat([h-l,(h-c.shift()).abs(),(l-c.shift()).abs()],axis=1).max(axis=1).rolling(14).mean()
    up=c>c.rolling(200).mean(); hh=h.rolling(10).max(); ll=l.rolling(10).min(); wr=(hh-c)/(hh-ll).replace(0,np.nan)*-100
    sig=(wr<-80)&up
    tpm={'down3q':0.3,'down3q4':0.4}.get(rule,TP)
    if rule=='tom':  # Dec 4 TradingView idea (Turn of the Month on Steroids): day >= 25 and 2 down closes -> buy at close; exit at the first close with RSI(2) > 65. No stop/target.
        dn=(c<c.shift()); sig=dn&dn.shift(1,fill_value=False)&pd.Series(D.index.day>=25,index=D.index)
        ch=c.diff(); ag=ch.clip(lower=0).ewm(alpha=0.5,adjust=False).mean(); al=(-ch).clip(lower=0).ewm(alpha=0.5,adjust=False).mean(); rsi2=100-100/(1+ag/al)
    if rule in ('down3','down3q','down3q4'): dn=(c<c.shift()); sig=dn&dn.shift(1,fill_value=False)&dn.shift(2,fill_value=False)&up   # 3 down closes in a row, above 200-day
    if rule=='wvf':  # Dec 4 round 2: Williams VIX Fix (TradingView ChrisMoody defaults 22/20/2.0/50/0.85): WVF=(22-day highest close - low)/that*100;
        # spike = WVF >= its 20-day mean + 2 sd OR >= 0.85 x its 50-day max. Buy at close on the FIRST spike day, index above 200-day. Exit at the close of the 2nd day in a row
        # without a spike, or after 10 days; stop 3 ATR; no target.
        hc=c.rolling(22).max(); w=(hc-l)/hc*100; sp=(w>=w.rolling(20).mean()+2*w.rolling(20).std())|(w>=0.85*w.rolling(50).max())
        sig=sp&~sp.shift(1,fill_value=False)&up; wex=~sp&~sp.shift(1,fill_value=False); tpm=1e9
    if rule=='cvr3':  # Dec 4 StockCharts ChartSchool idea (Connors CVR3 VIX timing): VIX closes >= 10% above its 10-day SMA (first day) and index above 200-day -> buy at close.
        V=yahoo('^VIX').close.reindex(D.index).ffill(); vm=V.rolling(10).mean(); sig=(V>=1.10*vm)&(V.shift()<1.10*vm.shift())&up; tpm=1e9   # no target
    trades=[]; pos=None
    for i in range(len(D)):
        d=D.index[i]
        if d<pd.Timestamp(START): continue
        if pos:
            ent,a,qty,d0=pos; cost=costp*c.iloc[i]
            if rule=='tom': px,why=(c.iloc[i],'RSI2 > 65 close') if rsi2.iloc[i]>65 else (None,None)
            elif GAPFILL and i>0 and D.open.iloc[i]!=c.iloc[i-1] and D.open.iloc[i]<=ent-SL*a: px=D.open.iloc[i]; why='stop (gap)'   # round 29 parity: a gap through the stop/TP fills at the open (Yahoo opens equal to the prior close = no data)
            elif GAPFILL and i>0 and D.open.iloc[i]!=c.iloc[i-1] and D.open.iloc[i]>=ent+tpm*a: px=D.open.iloc[i]; why='target (gap)'
            elif l.iloc[i]<=ent-SL*a: px=ent-SL*a; why='stop'
            elif h.iloc[i]>=ent+tpm*a: px=ent+tpm*a; why='target'
            elif rule=='wr10' and c.iloc[i]>h.iloc[i-1]: px=c.iloc[i]; why='close above prior high'
            elif rule=='wvf' and wex.iloc[i]: px=c.iloc[i]; why='2 days without a VIX-Fix spike'
            elif rule=='wvf' and (i-D.index.get_loc(d0))>=10: px=c.iloc[i]; why='10 days'
            elif rule=='cvr3' and V.iloc[i]<vm.iloc[i]: px=c.iloc[i]; why='VIX back under its 10-day average'
            elif rule=='cvr3' and (i-D.index.get_loc(d0))>=10: px=c.iloc[i]; why='10 days'
            else: px=None
            if px is not None:
                trades.append(dict(opened=str(d0.date()),closed=str(d.date()),why=why,pnl=round(qty*(px-ent)-qty*cost,2))); pos=None; continue
        if not pos and sig.iloc[i]:
            qty=(notional or NOTIONAL)/c.iloc[i]; pos=(c.iloc[i]+costp*c.iloc[i]*0.0,atr.iloc[i],qty,d)   # full round-trip cost charged at exit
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
    # Dec 3 run 3: TP 0.4 variant (chosen on 1990-2019, better in 2020-26: 2020-23 +$114/yr dd $113, 2024+ +$215 dd $175, win 92-93%; 1990-2011 +$90 dd $382).
    resq4=[]
    for n in ('US500','USTEC','DE30 (GER40)','UK100','JP225','FR40','AUS200','HK50'):
        s_,cp=MK[n]
        try: x=bot(n,s_,cp,rule='down3q4')
        except Exception as e: x=dict(bot=n,symbol=s_,error=str(e))
        x['rule']='down3q4'; resq4.append(x)
    # Dec 4 TradingView idea, US500 only: Turn of the Month 2-down (see /mnt/project-files/tradingview-check/README.md). Daily 1990-2026 at 0.14 lot:
    # $55/$49/$37 per yr (1990-2011/2012-23/2024+), win 83%, hold ~3 days, drop $175 open; beats random; 36/36 neighbours positive; USTEC fails drop.
    try: xt=bot('US500','^GSPC',MK['US500'][1],rule='tom')
    except Exception as e: xt=dict(bot='US500',symbol='^GSPC',error=str(e))
    xt['rule']='tom'
    # Dec 4 (2nd): same rule on US30 at Exness min lot 0.05 (~$2,500 notional): 1992-2026 $138/$65/$113 per yr (1992-2011/2012-23/2024+), win 81%, drop ~$378, beats random.
    # GER40 (drop $916), UK100 (2024+ loses), JP225 (drop $522) fail. US30 + US500 TOM together drop $512 -> do NOT run both in one $1k account.
    try: xu=bot('US30','^DJI',MK['US30'][1],rule='tom',notional=0.05*50700)
    except Exception as e: xu=dict(bot='US30',symbol='^DJI',error=str(e))
    xu['rule']='tom'
    json.dump(dict(start='2026-12-04',plan_total=xt.get('total_incl_open',0),plan_kill=KILL,bots=[xt,xu]),open(os.path.join(HERE,'ledger_tom.json'),'w'),indent=1)
    # Dec 4 (Supertrend/free-sites thread): StockCharts 'CVR3 VIX market timing' dip-buy, published defaults (VIX >= 1.10 x 10-day SMA, above 200-day),
    # exit when VIX closes back under its 10-day SMA or after 10 days, stop 3 ATR. Daily 1990-2026 USTEC 0.05 lot $64/$46/$56/$103 per yr
    # (1990-2011/2012-19/2020-23/2024+), win 71-77%, drop <= $297, beats random 90-100%; CFD minute check 2012-26 $48/$24/$108, drop $228. US500 0.14 lot weaker
    # (minute 2020-23 -$2/yr). ~60% of its entries happen while a 3-down/%R10/TOM trade is already open (same dips). SHADOW only.
    xc=[]
    for n_,s_,nt in (('USTEC','^NDX',0.05*27611),('US500','^GSPC',0.14*7406)):
        try: x=bot(n_,s_,MK[n_][1],rule='cvr3',notional=nt)
        except Exception as e: x=dict(bot=n_,symbol=s_,error=str(e))
        x['rule']='cvr3'; xc.append(x)
    json.dump(dict(start='2026-12-04',plan_total=round(sum(x.get('total_incl_open',0) for x in xc),2),plan_kill=KILL,bots=xc),open(os.path.join(HERE,'ledger_cvr3.json'),'w'),indent=1)
    # Dec 4 round 2 (indicator search): Williams VIX Fix dip, US500 0.14 lot. Daily 1990-2011/2012-19/2020-23/2024+: $33/$38/$54/$63 per yr, win 72-79%,
    # drop <= $129, beats random 100% in every era; 17/18 nearby settings positive in every era; CFD minute 2012-26 $36/$39/$57 (next-morning entry $34/$28/$41).
    # Other indices mixed (US30/RUT ok, non-US weak). ~75% of entries happen while a 3-down/%R10/TOM trade is open, ~58% while CVR3 is open. SHADOW only.
    try: xw=bot('US500','^GSPC',MK['US500'][1],rule='wvf',notional=0.14*7406)
    except Exception as e: xw=dict(bot='US500',symbol='^GSPC',error=str(e))
    xw['rule']='wvf'
    # Dec 4 round 4: same VIX Fix rule on GER40 (native DAX bars). Daily at $1k $19/$25/$59/$50 per yr (1990-2011/2012-19/2020-23/2024+),
    # CFD minute $26 (2012-May 2020) / $53 (2024+), drop <= $144 at $1k, 18/18 neighbours positive. Exness GER40 min lot ~ $2k notional
    # (all $ and drops double, 1990-2011 daily drop ~$352). SHADOW only, at min-lot size.
    try: xg=bot('DE30 (GER40)','^GDAXI',MK['DE30 (GER40)'][1],rule='wvf',notional=2000.0)
    except Exception as e: xg=dict(bot='DE30 (GER40)',symbol='^GDAXI',error=str(e))
    xg['rule']='wvf'
    json.dump(dict(start='2026-12-04',plan_total=round(xw.get('total_incl_open',0)+xg.get('total_incl_open',0),2),plan_kill=KILL,bots=[xw,xg]),open(os.path.join(HERE,'ledger_wvf.json'),'w'),indent=1)
    json.dump(dict(start='2026-12-04',plan_total=round(sum(x.get('total_incl_open',0) for x in resq4),2),plan_kill=PLAN_KILL,bots=resq4),open(os.path.join(HERE,'ledger_down3_quick04.json'),'w'),indent=1)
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
    rows+=[{'name':'RD 3-down quick TP0.4 '+x['bot'],'market':x['bot'],'size':'~$1,000 notional','status':'Stopped' if x.get('killed') else 'Shadow (run 3, TP 0.4 variant)',
           'today':x.get('last_signal','no data'),'open':'Open' if x.get('open_basket') else 'Flat','trades':len(x.get('trades',[])),'won':x.get('wins',0),
           'pnl_usd':x.get('total_incl_open',0.0),'drawdown_usd':0.0,'kill_usd':KILL} for x in resq4]
    # Dec 4 run 3 round 5: split sizing = half the 3-down (TP 0.8) + half the 3-down quick (TP 0.3) on each index. Best profit per drop in tests.
    for a,b in zip(res3,resq):
        rows.append({'name':'RD 3-down split (half 0.3 + half 0.8) '+a['bot'],'market':a['bot'],'size':'~$500 + ~$500 notional','status':'Shadow (run 3 sizing view)',
           'today':b.get('last_signal','no data'),'open':'Open' if (a.get('open_basket') or b.get('open_basket')) else 'Flat','trades':len(b.get('trades',[])),'won':(a.get('wins',0)+b.get('wins',0))/2,
           'pnl_usd':round(0.5*(a.get('total_incl_open',0.0)+b.get('total_incl_open',0.0)),2),'drawdown_usd':0.0,'kill_usd':KILL})
    rows.append({'name':'RD Turn of Month 2-down US500 (TradingView idea)','market':'US500','size':'~$1,000 notional (0.14 lot)','status':'Stopped' if xt.get('killed') else 'Shadow (Dec 4, TradingView idea)',
           'today':xt.get('last_signal','no data'),'open':'Open' if xt.get('open_basket') else 'Flat','trades':len(xt.get('trades',[])),'won':xt.get('wins',0),
           'pnl_usd':xt.get('total_incl_open',0.0),'drawdown_usd':0.0,'kill_usd':KILL})
    rows.append({'name':'RD Turn of Month 2-down US30 (TradingView idea)','market':'US30','size':'0.05 lot (~$2,500 notional)','status':'Stopped' if xu.get('killed') else 'Shadow (Dec 4, not with US500 TOM in one $1k account)',
           'today':xu.get('last_signal','no data'),'open':'Open' if xu.get('open_basket') else 'Flat','trades':len(xu.get('trades',[])),'won':xu.get('wins',0),
           'pnl_usd':xu.get('total_incl_open',0.0),'drawdown_usd':0.0,'kill_usd':KILL})
    rows.append({'name':'RD Williams VIX Fix dip US500 (TradingView indicator)','market':'US500','size':'0.14 lot','status':'Stopped' if xw.get('killed') else 'Shadow (Dec 4, indicator round 2)',
           'today':xw.get('last_signal','no data'),'open':'Open' if xw.get('open_basket') else 'Flat','trades':len(xw.get('trades',[])),'won':xw.get('wins',0),
           'pnl_usd':xw.get('total_incl_open',0.0),'drawdown_usd':0.0,'kill_usd':KILL})
    rows.append({'name':'RD Williams VIX Fix dip GER40 (TradingView indicator)','market':'GER40','size':'min lot (~$2k)','status':'Stopped' if xg.get('killed') else 'Shadow (Dec 4, indicator round 4)',
           'today':xg.get('last_signal','no data'),'open':'Open' if xg.get('open_basket') else 'Flat','trades':len(xg.get('trades',[])),'won':xg.get('wins',0),
           'pnl_usd':xg.get('total_incl_open',0.0),'drawdown_usd':0.0,'kill_usd':KILL})
    for x in xc:
        rows.append({'name':'RD CVR3 VIX spike dip '+x['bot']+' (StockCharts idea)','market':x['bot'],'size':'min lot (0.05 USTEC / 0.14 US500)','status':'Stopped' if x.get('killed') else ('Shadow (Dec 4, StockCharts idea)' if x['bot']=='USTEC' else 'Shadow (Dec 4, weak on US500)'),
           'today':x.get('last_signal','no data'),'open':'Open' if x.get('open_basket') else 'Flat','trades':len(x.get('trades',[])),'won':x.get('wins',0),
           'pnl_usd':x.get('total_incl_open',0.0),'drawdown_usd':0.0,'kill_usd':KILL})
    json.dump({'group':'Robust %R10 dip (10 indices)','updated_utc':now,'bots':rows},open(os.path.join(PG,'robust_dip.json'),'w'),indent=1)
    print(json.dumps(dict(plan_total=tot,bots=[(x['bot'],x.get('last_signal'),x.get('error')) for x in res])))
