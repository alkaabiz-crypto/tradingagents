# Round 28b: parity after switching the paper to decision-time 5-min prices (window Sep 15 - Oct 30 2026, the overlap of Yahoo 5-min data and the minute engine).
# Round 28: parity check: candidate_paper.py replay (Yahoo daily, CAND_START=2025-06-01) vs minute-engine signals (histdata CFD), Dec 2025 - Nov 2026, with max-2/day in close order.
import json, numpy as np, pandas as pd
src=open('r3l.py').read().split("report('candidate'")[0]; exec(src)
NM={'AUXAUD':'AUS200','JPXJPY':'JP225','HKXHKD':'HK50','UKXGBP':'UK100','GRXEUR':'DE30 (GER40)','FRXEUR':'FR40','SPXUSD':'US500','NSXUSD':'USTEC'}
ORD=['AUXAUD','JPXJPY','HKXHKD','UKXGBP','FRXEUR','SPXUSD','NSXUSD']
A=mins(0.3); A=A[A.m!='GRXEUR']; A['day']=pd.DatetimeIndex(A.day)
k=A[['day','m']].drop_duplicates().copy(); k['o']=k.m.map({m:i for i,m in enumerate(ORD)}); k=k.sort_values(['day','o']); k['rk']=k.groupby('day').cumcount(); k=k[k.rk<2]
bt=set((str(d.date()),NM[m]) for d,m in zip(k.day,k.m) if pd.Timestamp('2026-09-15')<=d<=pd.Timestamp('2026-10-30'))
L=json.load(open('/tmp/claude-0/par/ledger_candidate.json'))
pp=set((t['opened'],t['index']) for t in L['trades'] if '2026-09-15'<=t['opened']<='2026-10-30')
print('engine',len(bt),'paper',len(pp),'both',len(bt&pp))
print('engine only',sorted(bt-pp)); print('paper only',sorted(pp-bt))
print('minute data last day', A.day.max())
