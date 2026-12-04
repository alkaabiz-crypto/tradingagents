"""Run 3 real-money CANDIDATE (Dec 4 2026, research/robust_daily_24h/README.md Run 3 round 11). SHADOW paper, tradingagents only.
Rule: 3 down closes in a row on an index that is above its 200-day average -> buy at that index's cash close, ~$1,000 notional split in two halves:
half takes profit at +0.3 ATR14, half at +0.8 ATR14; both stop at -3 ATR14 (ATR fixed at entry). No other exit, no adds.
US500/USTEC/JP225 (round 12, Exness min lots ~$1,020/$1,250/$1,250): one min-lot order, TP +0.4 ATR, stop -3 ATR. GER40 skipped (min lot ~$2,000).
Cap: at most 2 new signals per calendar day, taken in close-time order (AUS200, JP225, HK50, UK100, GER40, FR40, US500, USTEC); skip an index already holding.
Tests at Exness min lots (minute CFD 2012-26, DST-checked; daily 1990-2011): 1990-2011 +$97/yr dd $324 | 2012-19 +$96 dd $230 | 2020-23 +$126 dd $107 | 2024+ +$247 dd $135,
win 88-92%; random-day versions much worse. Costs: assumed Exness spreads (non-US min lots unverified). Within a day stop is assumed before target."""
import json, os, sys, numpy as np, pandas as pd
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
from robust_dip_paper import yahoo, MK
START=os.environ.get('CAND_START','2026-12-04'); ORDER=['AUS200','JP225','HK50','UK100','DE30 (GER40)','FR40','US500','USTEC']; KILL=-300.0
MINLOT_USD={'US500':0.14*7300.0,'USTEC':0.05*25000.0,'JP225':1250.0}; SKIP={'DE30 (GER40)'}   # round 12b: Exness min lots; GER40 min lot ~$2,000 > 3.5 x $500 -> skipped (same threshold as EA v1.11 InpSkipRatio 3.5)   # min-lot notional at about today's prices (round 12)
def main():
    data={}
    for n in ORDER:
        s,cp=MK[n]; D=yahoo(s)
        if (pd.Timestamp.now('UTC').tz_localize(None).normalize()==D.index[-1]) and pd.Timestamp.now('UTC').hour<22 and s in ('^GSPC','^NDX'): D=D.iloc[:-1]
        h,l,c=D.high,D.low,D.close; atr=pd.concat([h-l,(h-c.shift()).abs(),(l-c.shift()).abs()],axis=1).max(axis=1).rolling(14).mean()
        dn=c<c.shift(); sig=dn&dn.shift(1,fill_value=False)&dn.shift(2,fill_value=False)&(c>c.rolling(200).mean())
        data[n]=(D,atr,sig,cp)
    days=sorted(set().union(*[set(v[0].index[v[0].index>=pd.Timestamp(START)]) for v in data.values()]))
    pos={}; trades=[]; today=[]
    for d in days:
        taken=0
        for n in ORDER:
            D,atr,sig,cp=data[n]
            if d not in D.index: continue
            i=D.index.get_loc(d); h,l,c=D.high.iloc[i],D.low.iloc[i],D.close.iloc[i]
            for half in [k for k in list(pos) if k[0]==n]:
                ent,a,qty,d0,tpm=pos[half]; px=why=None
                if l<=ent-3*a: px,why=ent-3*a,'stop'
                elif h>=ent+tpm*a: px,why=ent+tpm*a,'target'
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
    for (n,part),(ent,a,qty,d0,tpm) in pos.items(): D,_,_,cp=data[n]; fl+=qty*(D.close.iloc[-1]-ent)-qty*cp*D.close.iloc[-1]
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
