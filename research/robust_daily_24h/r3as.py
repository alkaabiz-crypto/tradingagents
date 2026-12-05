# Round 39: Mix A missed entries on minute CFD data. (a) skip 10/25/50% of entries at random; (b) late: enter one session later at decision time (signal shifted 1 day).
import numpy as np, pandas as pd, sigs
exec(open('r3ao.py').read().split("M=minute()")[0])
M=minute(); rep('Mix A base',pd.concat([M,tom]))
for f in (0.1,0.25,0.5):
    for s in (1,2):
        rng=np.random.default_rng(s); keep=rng.random(len(M))>f; rep(f'skip {int(f*100)}% seed{s}',pd.concat([M[keep],tom]))
mk=sigs.make
sigs.make=lambda *a,**k: np.r_[0,np.asarray(mk(*a,**k))[:-1]]
rep('enter 1 session late',pd.concat([minute(),tom]))
