"""Run 3 real-money CANDIDATE (Dec 4 2026, research/robust_daily_24h/README.md Run 3 round 11). SHADOW paper, tradingagents only.
Rule: 3 down closes in a row on an index that is above its 200-day average -> buy at that index's cash close, ~$1,000 notional split in two halves:
half takes profit at +0.3 ATR14, half at +0.8 ATR14; both stop at -3 ATR14 (ATR fixed at entry). No other exit, no adds.
US500/USTEC/JP225 (round 12, Exness min lots ~$1,020/$1,250/$1,250): one min-lot order, TP +0.4 ATR, stop -3 ATR. GER40 skipped (min lot ~$2,000).
Cap: at most 2 new signals per calendar day, taken in close-time order (AUS200, JP225, HK50, UK100, GER40, FR40, US500, USTEC); skip an index already holding.
Tests at Exness min lots (minute CFD 2012-26, DST-checked; daily 1990-2011): 1990-2011 +$97/yr dd $324 | 2012-19 +$96 dd $230 | 2020-23 +$126 dd $107 | 2024+ +$247 dd $135,
win 88-92%; random-day versions much worse.
Round 28b (Dec 4): signals and entries use the index price at the backtest/EA decision time (15:55 NY for US500/USTEC, 14:55 Tokyo, 15:55 Sydney/HK, 16:25 London, 17:25 Paris/Berlin) from Yahoo 5-min bars, and exits follow the 5-min path (stop first inside a bar, gaps fill at the bar open). Costs: assumed Exness spreads (non-US min lots unverified). Within a day stop is assumed before target."""
import json, os, sys, numpy as np, pandas as pd
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
from robust_dip_paper import MK
from dec5m import dec_prices, DEC
import urllib.request, urllib.parse
def yahoo(sym):   # round 28: like robust_dip_paper.yahoo but keeps the open (needed for gap fills)
    u=f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?interval=1d&range=2y"
    r=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=60))["chart"]["result"][0]
    q=r["indicators"]["quote"][0]; idx=pd.to_datetime(np.array(r["timestamp"])+r['meta'].get('gmtoffset',0),unit='s').normalize()
    D=pd.DataFrame({k:q[k] for k in ("open","high","low","close")},index=idx).dropna(); return D[~D.index.duplicated(keep='last')]
START=os.environ.get('CAND_START','2026-12-04'); ORDER=['AUS200','JP225','HK50','UK100','DE30 (GER40)','FR40','US500','USTEC']; KILL=-300.0
MINLOT_USD={'US500':0.14*7300.0,'USTEC':0.05*25000.0,'JP225':1250.0}; SKIP={'DE30 (GER40)'}   # round 12b: Exness min lots; GER40 min lot ~$2,000 > 3.5 x $500 -> skipped (same threshold as EA v1.11 InpSkipRatio 3.5)   # min-lot notional at about today's prices (round 12)
def main():
    data={}
    for n in ORDER:
        s,cp=MK[n]; D=yahoo(s)
        # round 28b parity: decide on the index price at the backtest/EA decision time (exchange-local, e.g. 15:55 NY), not the official close.
        # Yahoo 5-min bars give it for the last ~60 days; older days (only used for the 200-day average and ATR) keep the official close.
        try: dp,endt,B=dec_prices(s)
        except Exception as e: dp,endt,B=pd.Series(dtype=float),pd.Series(dtype='datetime64[ns, UTC]'),None; print('5m data missing',n,e)
        now=pd.Timestamp.now('UTC')
        if len(endt) and endt.index[-1]==D.index[-1] and endt.iloc[-1]>now: dp=dp.iloc[:-1]; endt=endt.iloc[:-1]   # today's decision time not reached yet
        D=D.copy(); D['dclose']=D.close; common=D.index.intersection(dp.index); D.loc[common,'dclose']=dp.loc[common]
        D=D[(D.index<=dp.index[-1])] if len(dp) else D   # no day after the last decision price
        h,l,c=D.high,D.low,D.dclose; atr=pd.concat([h-l,(h-c.shift()).abs(),(l-c.shift()).abs()],axis=1).max(axis=1).rolling(14).mean()
        dn=c<c.shift(); sig=dn&dn.shift(1,fill_value=False)&dn.shift(2,fill_value=False)&(c>c.rolling(200).mean())
        data[n]=(D,atr,sig,cp,endt,B)
    days=sorted(set().union(*[set(v[0].index[v[0].index>=pd.Timestamp(START)]) for v in data.values()]))
    pos={}; trades=[]; today=[]
    for d in days:
        taken=0
        for n in ORDER:
            D,atr,sig,cp,endt,B=data[n]
            if d not in D.index: continue
            i=D.index.get_loc(d); h,l,c=D.high.iloc[i],D.low.iloc[i],D.dclose.iloc[i]
            for half in [k for k in list(pos) if k[0]==n]:
                ent,a,qty,d0,tpm=pos[half]; px=why=None; up_,dn_=ent+tpm*a,ent-3*a
                if B is not None and d in endt.index and d0 in endt.index:
                    prev=endt[endt.index<d]; t0=prev.iloc[-1] if len(prev) else endt[d0]
                    bars=B[(B.index>=t0)&(B.index<endt[d])]   # 5-min path from the last decision time to today's
                    for _,b in bars.iterrows():   # gap through a level fills at the bar open; inside a bar the stop is assumed first
                        if b.open>=up_: px,why=b.open,'target (gap)'; break
                        if b.open<=dn_: px,why=b.open,'stop (gap)'; break
                        if b.low<=dn_: px,why=dn_,'stop'; break
                        if b.high>=up_: px,why=up_,'target'; break
                else:
                    o_=D.open.iloc[i]; gap_ok=i>0 and o_!=D.close.iloc[i-1]   # daily fallback: gap through TP/stop fills at the open; Yahoo opens equal to the prior close are treated as no data
                    if gap_ok and o_>=up_: px,why=o_,'target (gap)'
                    elif gap_ok and o_<=dn_: px,why=o_,'stop (gap)'
                    elif l<=dn_: px,why=dn_,'stop'
                    elif h>=up_: px,why=up_,'target'
                if px is not None: trades.append(dict(index=n,part=half[1],opened=str(d0.date()),closed=str(d.date()),why=why,pnl=round(qty*(px-ent)-qty*cp*c,2))); del pos[half]
            if sig.iloc[i] and n not in SKIP and not any(k[0]==n for k in pos) and taken<2:
                if n in MINLOT_USD:   # Exness min lot is too big to split (US500 0.14 lot, USTEC 0.05 lot): ONE min-lot order, TP 0.4 ATR
                    pos[(n,'single 0.4')]=(c,atr.iloc[i],MINLOT_USD[n]/c,d,0.4)
                else:
                    qty=500.0/c
                    for part,tpm in (('quick 0.3',0.3),('big 0.8',0.8)): pos[(n,part)]=(c,atr.iloc[i],qty,d,tpm)
                taken+=1
                if d==days[-1]: today.append(n)
    fl=0.0
    for (n,part),(ent,a,qty,d0,tpm) in pos.items(): D,_,_,cp,_,_=data[n]; fl+=qty*(D.dclose.iloc[-1]-ent)-qty*cp*D.dclose.iloc[-1]
    real=round(sum(t['pnl'] for t in trades),2); tot=round(real+fl,2)
    out=dict(start=START,rule=__doc__,realized=real,total_incl_open=tot,killed=bool(tot<=KILL),open=[dict(index=k[0],part=k[1],entry=round(v[0],2),opened=str(v[3].date())) for k,v in pos.items()],
             trades=trades,buy_today=today,last_day=str(days[-1].date()) if days else None)
    json.dump(out,open(os.path.join(HERE,'ledger_candidate.json'),'w'),indent=1)
    PG=os.path.join(os.path.dirname(HERE),'paper_groups'); os.makedirs(PG,exist_ok=True)
    rows=[{'name':'RD candidate: 3-down split, max 2/day','market':'8 indices','size':'~$500 + ~$500 per signal','status':'Stopped' if out['killed'] else 'Shadow (real-money candidate)',
           'today':('BUY at close: '+', '.join(today)) if today else 'none','open':'Open' if pos else 'Flat','trades':len(trades),'won':int(sum(bool(t['pnl']>0) for t in trades)),
           'pnl_usd':float(tot),'drawdown_usd':0.0,'kill_usd':KILL}]
    json.dump({'group':'Robust 3-down candidate','updated_utc':pd.Timestamp.now('UTC').strftime('%Y-%m-%d %H:%M'),'bots':rows},open(os.path.join(PG,'robust_candidate.json'),'w'),indent=1)
    print(json.dumps(dict(total=tot,open=len(pos),today=today)))
if __name__=='__main__': main()
