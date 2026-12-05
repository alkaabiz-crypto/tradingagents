# Round 47 data: rebuild US500/USTEC minute npz with decision 15:45/15:50/15:58 NY into /home/user/hd/dsens (never overwrites the main files).
import sys, numpy as np; sys.path.insert(0,'/home/user/hd/new'); import prep
_s=np.savez
for dec in ('15:45','15:50','15:58'):
    for p in ('SPXUSD','NSXUSD'):
        prep.CFG[p]=('ny','09:30',dec)
        np.savez=lambda f,**k: _s(f'/home/user/hd/dsens/{f[:-4]}_{dec.replace(":","")}.npz',**k)
        prep.build(p)
np.savez=_s
