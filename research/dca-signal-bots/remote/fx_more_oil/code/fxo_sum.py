# Summarise fx_more_oil runs: portall + quickval PASS rows.
import pandas as pd, sys, os
MK = sys.argv[1:]
keys = ['n','dirm','win','step','stepm','ne','am','tp','stop','exit','addm','filt']
for P in MK:
    pa = pd.read_csv(f'res/portall_{P}.csv'); qv = pd.read_csv(f'res/quickval_{P}.csv')
    print(f'## {P}: portall PASS {int(pa.PASS.sum())}/9, quickval PASS {int(qv.PASS.sum())}/{len(qv)}')
    for _, r in pa[pa.PASS].iterrows(): print('  portall', r.bot, '| pre', r.pre, '| post', r.post, '|', r.years)
    for _, r in qv[qv.PASS].iterrows():
        print('  cfg', tuple(r[k] for k in keys)); print('   pre', r.pre, '|', r.pre_base, '| sp', r.pre_sp); print('   post', r.post, '|', r.post_base, '| sp', r.post_sp)
        print('   wk', r.wk, '| yr1', r.yr1, '| neigh', r.neigh); print('   years', r.years)
