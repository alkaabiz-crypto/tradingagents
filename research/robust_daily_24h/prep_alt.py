import sys; sys.path.insert(0,'/home/user/hd/new'); sys.path.insert(0,'/home/user/hd'); import os; os.chdir('/home/user/hd')
import prep, numpy as np
p,dec=sys.argv[1],sys.argv[2]; tz,s0,_=prep.CFG[p]; prep.CFG[p]=(tz,s0,dec)
prep.build(p); os.replace(f'm_{p}.npz',f'alt/m_{p}_{dec.replace(":","")}.npz')
