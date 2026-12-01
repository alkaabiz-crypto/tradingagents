import numpy as np, pandas as pd
from core import tpo
def first_true(row):
    w=np.flatnonzero(row); return w[0] if len(w) else -1
def gen(B, last_entry_min=None):
    """Return entries DataFrame: d (day idx), k (bar idx, entry at that bar's close or at limit level), dir, px, setup."""
    H,L,C,O,D=B['H'],B['L'],B['C'],B['O'],B['D']; nd,nt=H.shape; idx=B['a']==570
    tick=C[-1,-1]*0.00005
    out=[]
    def add(name,d,k,dr,px): out.append((name,d,k,dr,px))
    IBk=60
    lastk=nt-31 if last_entry_min is None else last_entry_min
    pvah=D.pvah.values; pval=D.pval.values; ppoc=D.ppoc.values; ph=D.ph.values; pl=D.pl.values; pc=D.pc.values; atr=D.atr.values
    cs=np.cumsum(C,1)/np.arange(1,nt+1)   # TWAP proxy for VWAP
    checks=[60,90,120,150] if idx else [60,120,240,330]   # idx: 10:30..12:00 ; fx: 4:00,5:00,7:00,8:30 NY
    dev={kc:np.array([tpo(H[d,:kc],L[d,:kc],C[-1,-1]*0.0002) for d in range(nd)]) for kc in checks}
    for d in range(1,nd):
        if not np.isfinite(atr[d]) or not np.isfinite(pvah[d]): continue
        o=O[d,0]
        # A/B/C value building higher/lower at checkpoint
        for kc in checks:
            poc,vah,val=dev[kc][d]
            for dr,cond in ((1,poc>pvah[d]),(-1,poc<pval[d])):
                if not cond: continue
                add(f'vbh_mkt{kc}',d,kc-1,dr,C[d,kc-1])
                lvl=val if dr>0 else vah     # pullback to today's developing value edge
                hit=(L[d,kc:lastk]<lvl-tick) if dr>0 else (H[d,kc:lastk]>lvl+tick)
                j=first_true(hit)
                if j>=0: add(f'vbh_dvedge{kc}',d,kc+j,dr,min(lvl,O[d,kc+j]) if dr>0 else max(lvl,O[d,kc+j]))
                lvl=pvah[d] if dr>0 else pval[d]  # retest of prior value edge
                hit=(L[d,kc:lastk]<lvl-tick) if dr>0 else (H[d,kc:lastk]>lvl+tick)
                j=first_true(hit)
                if j>=0: add(f'vbh_pvedge{kc}',d,kc+j,dr,min(lvl,O[d,kc+j]) if dr>0 else max(lvl,O[d,kc+j]))
                lvl=poc                        # pullback to today's developing POC
                hit=(L[d,kc:lastk]<lvl-tick) if dr>0 else (H[d,kc:lastk]>lvl+tick)
                j=first_true(hit)
                if j>=0: add(f'vbh_dpoc{kc}',d,kc+j,dr,min(lvl,O[d,kc+j]) if dr>0 else max(lvl,O[d,kc+j]))
        # D: open outside value, limit at prior POC
        for dr,cond in ((1,o>pvah[d]),(-1,o<pval[d])):
            if cond:
                lvl=ppoc[d]; hit=(L[d,1:lastk]<lvl-tick) if dr>0 else (H[d,1:lastk]>lvl+tick); j=first_true(hit)
                if j>=0: add('pocmag',d,1+j,dr,min(lvl,O[d,1+j]) if dr>0 else max(lvl,O[d,1+j]))
        # E: 80% rule: open outside value, a 30-min bar closes back inside -> go toward the far side
        for dr,cond in ((1,o<pval[d]),(-1,o>pvah[d])):
            if not cond: continue
            for k in range(29,lastk,30):
                if pval[d]<C[d,k]<pvah[d]: add('r80',d,k,dr,C[d,k]); break
        # F: initial balance breakout (stop entry)
        ibh=H[d,:IBk].max(); ibl=L[d,:IBk].min()
        j1=first_true(H[d,IBk:lastk]>ibh+tick); j2=first_true(L[d,IBk:lastk]<ibl-tick)
        if j1>=0 and (j2<0 or j1<j2): add('ibbo',d,IBk+j1,1,max(ibh+tick,O[d,IBk+j1]))
        if j2>=0 and (j1<0 or j2<j1): add('ibbo',d,IBk+j2,-1,min(ibl-tick,O[d,IBk+j2]))
        # G: IB break failure: breaks IB, then closes back inside -> fade
        if j1>=0:
            r=first_true(C[d,IBk+j1:lastk]<ibh)
            if r>=0: add('ibfail',d,IBk+j1+r,-1,C[d,IBk+j1+r])
        if j2>=0:
            r=first_true(C[d,IBk+j2:lastk]>ibl)
            if r>=0: add('ibfail',d,IBk+j2+r,1,C[d,IBk+j2+r])
        # J: failed auction at prior day low/high: trade through, then close back -> reverse
        j=first_true(L[d,1:lastk]<pl[d]-tick)
        if j>=0:
            r=first_true(C[d,1+j:lastk]>pl[d])
            if r>=0 and r<=30: add('fail_pl',d,1+j+r,1,C[d,1+j+r])
        j=first_true(H[d,1:lastk]>ph[d]+tick)
        if j>=0:
            r=first_true(C[d,1+j:lastk]<ph[d])
            if r>=0 and r<=30: add('fail_pl',d,1+j+r,-1,C[d,1+j+r])
        # K: trend day pullback to TWAP (after 10:30 / 1h in), price above prior VAH
        for dr in (1,-1):
            cond=(C[d,IBk-1]>pvah[d] and C[d,IBk-1]>cs[d,IBk-1]) if dr>0 else (C[d,IBk-1]<pval[d] and C[d,IBk-1]<cs[d,IBk-1])
            if cond:
                hit=(L[d,IBk:lastk]<cs[d,IBk-1:lastk-1]-tick) if dr>0 else (H[d,IBk:lastk]>cs[d,IBk-1:lastk-1]+tick); j=first_true(hit)
                if j>=0: add('twap_pull',d,IBk+j,dr,cs[d,IBk+j-1])
        # I: gap fade to prior close (enter at first-minute close)
        g=(o-pc[d])/atr[d]
        if g<-0.15: add('gapfade',d,0,1,C[d,0])
        if g>0.15: add('gapfade',d,0,-1,C[d,0])
        # H: fixed times both directions (filters choose)
        for k in ([4,30,60,90,150,210,270,330] if idx else [0,120,300,330,420,540,660]):
            if k<lastk:
                add(f't{k}',d,k,1,C[d,k]); add(f't{k}',d,k,-1,C[d,k])
    E=pd.DataFrame(out,columns=['setup','d','k','dir','px'])
    E['ib']=E.setup.str.match(r'(vbh_dvedge|vbh_pvedge|vbh_dpoc|pocmag|ibbo|twap_pull)').astype(np.int64)
    return E
