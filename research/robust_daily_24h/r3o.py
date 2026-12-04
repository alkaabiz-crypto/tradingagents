# Round 12b: real Exness min-lot notionals: US500 ~$1,020, USTEC ~$1,250, GER40 ~$2,050, JP225 ~$1,250 (MT5 thread); others $500 halves.
import numpy as np, pandas as pd
src=open('r3l.py').read().split("report('candidate'")[0]; exec(src)
ML={'SPXUSD':1020,'NSXUSD':1250,'GRXEUR':2050,'JPXJPY':1250}
def build(f,single,off):
    A=f(0.3); B=f(0.8); C=f(0.4); parts=[]
    for m in G.MK:
        if m in off: continue
        if m in single: parts.append(C[C.m==m].assign(pnl=lambda x:x.pnl*ML[m]/1000))
        else: parts+= [A[A.m==m].assign(pnl=lambda x:x.pnl*0.5), B[B.m==m].assign(pnl=lambda x:x.pnl*0.5)]
    return pd.concat(parts).sort_values('date')
US=['SPXUSD','NSXUSD']
for name,single,off in (('US single, GER/JP split $500 (old test)',US,[]),('US+GER+JP single at real min lot',US+['GRXEUR','JPXJPY'],[]),
                        ('US+JP single, GER off',US+['JPXJPY'],['GRXEUR']),('US single, GER+JP off',US,['GRXEUR','JPXJPY'])):
    report(name[:30],build(mins,single,off),build(dailies,single,off)); print('   ',name)
# per index contribution at real size, single TP0.4
for m in ('GRXEUR','JPXJPY'):
    report(m+' single',build(mins,[m],[x for x in G.MK if x!=m]),build(dailies,[m],[x for x in G.MK if x!=m]))
