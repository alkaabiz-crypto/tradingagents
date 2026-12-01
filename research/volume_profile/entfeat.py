import numpy as np
def efeat(B,g):
    """Entry-level filters incl. order-flow proxies from 1-min bars (no real volume/footprint in the data)."""
    H,L,C,O,D=B['H'],B['L'],B['C'],B['O'],B['D']; d=g.d.values; k=g.k.values; dr=g.dir.values; px=g.px.values
    atr=D.atr.values[d]; n=len(d); f={}; ibf=g.ib.values
    dl=np.zeros(n); div=np.zeros(n,bool); ab=np.zeros(n,bool); tw=np.zeros(n); rs=np.zeros(n); lvl=np.zeros(n,bool); mom=np.zeros(n)
    levels=np.column_stack([D[c].values[d] for c in ['ppoc','pvah','pval','ph','pl','pc']])
    for i in range(n):
        b=k[i]+1-ibf[i]; a=max(0,b-30)
        h=H[d[i],a:b]; l=L[d[i],a:b]; c=C[d[i],a:b]; o=O[d[i],a:b]
        clv=((c-l)-(h-c))/np.maximum(h-l,1e-9)   # close-location value: +1 buying, -1 selling
        dl[i]=dr[i]*clv.mean()
        lowest=(L[d[i],:b].min()==l.min()) if dr[i]>0 else (H[d[i],:b].max()==h.max())
        div[i]=lowest and dl[i]>0.05
        rr=h-l; last=-1
        ab[i]=(rr[last]>2*rr.mean()) and ((clv[last]>0.5) if dr[i]>0 else (clv[last]<-0.5))
        tw[i]=dr[i]*(px[i]-C[d[i],:b].mean())/atr[i]
        rs[i]=(H[d[i],:b].max()-L[d[i],:b].min())/atr[i]
        lvl[i]=np.nanmin(np.abs(levels[i]-px[i]))<0.05*atr[i]
        mom[i]=dr[i]*(c[-1]-c[0])/atr[i]
    f['of_with']=dl>0.1; f['of_against']=dl<-0.1; f['of_div']=div; f['absorb']=ab
    f['tw_with']=tw>0; f['tw_against']=tw<0; f['rs_small']=rs<0.5; f['rs_big']=rs>0.9; f['at_level']=lvl
    f['mom_with']=mom>0.1; f['mom_against']=mom<-0.1
    t=k/ (60 if B['a']==570 else 60)
    f['early']=k<90; f['mid']=(k>=90)&(k<270); f['late']=k>=270
    names=list(f); return names,np.column_stack([f[x] for x in names])
