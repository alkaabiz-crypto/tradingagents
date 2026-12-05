# Round 38: Mix A cost stress on minute CFD data: spread+slip multiplied x1.5/x2/x3/x5 on the minute legs (TOM daily leg unchanged). Late entry approximated as extra cost.
import numpy as np, pandas as pd
exec(open('r3ao.py').read().split("M=minute()")[0])
MK0=dict(G.MK)
for m in (1,1.5,2,3,5):
    G.MK.update({k:(v[0],v[1]*m) for k,v in MK0.items()})
    rep(f'Mix A cost x{m}',pd.concat([minute(),tom]))
