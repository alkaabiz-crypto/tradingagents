import sys; sys.path.insert(0,'/home/user/nbcode'); from nb import *
import pickle
R={}
for mk in MK:
    D=load(mk); pickle.dump(D,open(f'/home/user/st/D_{mk}.pkl','wb'))
    s=signals(D); print(mk,'days',len(D['days']),'signals',len(s),'long',sum(1 for x in s if x[2]>0))
    T=run(mk,D,s); print(' ORIGINAL hold to 15:45:',stats(T))
    T=run(mk,D,s,trail=4); print(' ORIGINAL +4ATR trail:',stats(T))
    T=run(mk,D,s,trail=0.5); print(' trail armed at 0.5ATR:',stats(T))
