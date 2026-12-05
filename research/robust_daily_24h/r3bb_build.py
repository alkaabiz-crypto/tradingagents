# Round 48 data: rebuild UK100/JP225/FR40 minute npz at 4 decision minutes into /home/user/hd/dsens (main files untouched).
import sys, numpy as np; sys.path.insert(0,'/home/user/hd/new'); import prep
_s=np.savez
for p,decs in (('UKXGBP',('16:15','16:20','16:25','16:28')),('JPXJPY',('14:45','14:50','14:55','14:58')),('FRXEUR',('17:15','17:20','17:25','17:28'))):
    for dec in decs:
        tz,s0,_=prep.CFG[p]; prep.CFG[p]=(tz,s0,dec)
        np.savez=lambda f,**k: _s(f'/home/user/hd/dsens/{f[:-4]}_{dec.replace(":","")}.npz',**k)
        prep.build(p)
np.savez=_s
