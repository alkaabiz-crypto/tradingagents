# Round 37: Mix A with 3-down USTEC leg dropped or swapped for frozen 3-down GER40 ($1000 notional; GER40 Exness min lot unverified). Half weight is impossible at min lot.
import numpy as np, pandas as pd
exec(open('r3ao.py').read().split("M=minute()")[0])
print('daily rules',MA.rule.unique(),flush=True)
M=minute(); base=pd.concat([M,tom])
g=G.run((('downN',3),None,0.8,3.0,'none','once'),'GRXEUR'); g=g.assign(leg='down3 GER40')[['date','pnl','leg']]
rep('Mix A minute',base)
rep('Mix A minus USTEC',base[base.leg!='down3 USTEC'])
rep('Mix A USTEC->GER40',pd.concat([base[base.leg!='down3 USTEC'],g]))
