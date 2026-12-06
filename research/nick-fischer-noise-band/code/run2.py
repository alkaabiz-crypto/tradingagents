import sys; sys.path.insert(0,'/home/user/nbcode'); from nb import *
import pickle
rows=[]
for mk in MK:
    D=pickle.load(open(f'/home/user/st/D_{mk}.pkl','rb')); s=signals(D)
    print(mk,'days/yr', pd.Series(D['days'].year).value_counts().sort_index().to_dict())
    for tp in (0.05,0.1,0.15,0.2,0.3,0.5,None):
        for sl in (0.25,0.5,1.0,None):
            if tp is None and sl is None: continue
            T=run(mk,D,s,tp=tp,sl=sl); st=stats(T)
            a,b=st['2012-23'],st['2024+']
            rows.append((mk,tp,sl,a['n'],a['win'],a['usd_yr'],a['dd'],a['t'],b['n'],b['win'],b['usd_yr'],b['dd'],b['t']))
df=pd.DataFrame(rows,columns=['mk','tp','sl','n_in','win_in','yr_in','dd_in','t_in','n_out','win_out','yr_out','dd_out','t_out'])
pd.set_option('display.width',250); print(df.to_string()); df.to_csv('/home/user/st/grid.csv',index=False)
