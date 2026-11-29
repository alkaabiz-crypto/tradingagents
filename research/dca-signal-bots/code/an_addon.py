import pandas as pd,sys
pd.set_option('display.width',250)
GR=['ne','stepabs','trail','tptr','news','filt']
D=pd.read_csv(f'res/addon_{sys.argv[1]}.csv')
b=D[(D['ne'].isna())&(D.stepabs==0)&(D.trail==0)&(D.tptr==0)&(D.news=='none')&(D.filt=='none')].iloc[0]
ok=(D.pre_pnl>b.pre_pnl)&(D.post_pnl>b.post_pnl)&(D.pre_dd<=300)&(D.post_dd<=300)
print('base',round(b.pre_pnl),round(b.pre_dd),round(b.post_pnl),round(b.post_dd),'| better both periods:',ok.sum(),'of',len(D))
for k in GR: print(' ',k,D[ok].groupby(k,dropna=False).size().to_dict())
# one change at a time
for k in GR:
    m=pd.Series(True,index=D.index)
    for j in GR:
        if j==k: continue
        m&= D[j].isna() if j=='ne' else (D[j]==(0 if j in('stepabs','trail','tptr') else 'none'))
    print('ONLY',k); print(D[m][[k,'pre_pnl','pre_dd','post_pnl','post_dd']].round(0).to_string(index=False))
print(D[ok].assign(s=lambda x:x.pre_pnl/x.pre_pnl.max()+x.post_pnl/x.post_pnl.max()).sort_values('s',ascending=False).head(12).round(0).to_string())
