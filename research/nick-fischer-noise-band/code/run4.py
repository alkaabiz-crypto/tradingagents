import sys; sys.path.insert(0,'/home/user/nbcode'); from nb import *
import pickle
D=pickle.load(open('/home/user/st/D_USTEC.pkl','rb')); s=signals(D)
for sl in (0.25,0.5):
    T=run('USTEC',D,s,sl=sl); y=T.groupby(T.day.dt.year).usd.agg(['sum','count',lambda x:(x>0).mean()*100]).round(0)
    print('USTEC sl',sl,'per year $:',y['sum'].to_dict()); 
    # cost x2 stress
    MK['USTEC']['cost']=4.0; T2=run('USTEC',D,s,sl=sl); print('  cost x2:',stats(T2)); MK['USTEC']['cost']=2.0
    # longs vs shorts
    for d in (1,-1): print('  dir',d,stats(T[T.dir==d]))
