# Round 30: robust_dip_paper bots on decision-time prices (RD_DECPX) vs official closes: signal-day match with the minute engine's 3-down (TP 0.8) signals, Sep 15 - Oct 30 2026.
import os, sys, json, subprocess, numpy as np, pandas as pd
src=open('r3l.py').read().split("report('candidate'")[0]; exec(src)
NM={'AUXAUD':'AUS200','JPXJPY':'JP225','HKXHKD':'HK50','UKXGBP':'UK100','GRXEUR':'DE30 (GER40)','FRXEUR':'FR40','SPXUSD':'US500','NSXUSD':'USTEC'}
A=mins(0.8); A['day']=pd.DatetimeIndex(A.day)
eng=set((str(d.date()),NM[m]) for d,m in zip(A.day,A.m) if pd.Timestamp('2026-09-15')<=d<=pd.Timestamp('2026-10-30'))
code='''
import os,json,robust_dip_paper as R
out=[]
for nm in ('US500','USTEC','DE30 (GER40)','UK100','JP225','FR40','AUS200','HK50'):
    s,cp=R.MK[nm]; x=R.bot(nm,s,cp,rule='down3')
    out+= [(t['opened'],nm) for t in x['trades']]
print(json.dumps(out))'''
for dec in ('0','1'):
    env=dict(os.environ,RD_START='2026-09-15',RD_DECPX=dec,PYTHONPATH='/tmp/claude-0/par')
    o=subprocess.run([sys.executable,'-c',code],env=env,capture_output=True,text=True,cwd='/tmp/claude-0/par').stdout.strip().splitlines()[-1]
    pp=set(tuple(x) for x in json.loads(o) if '2026-09-15'<=x[0]<='2026-10-30')
    print('decision-time' if dec=='1' else 'official close',f'engine {len(eng)} paper {len(pp)} both {len(eng&pp)}','engine only',sorted(eng-pp),'paper only',sorted(pp-eng))
