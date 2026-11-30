# Per-passer walk-forward: each quickval PASS config on 2012-19 and on 2020-26.
import sys; MK=sys.argv[1:]; sys.argv=["x",MK[0],"0","ibs,ibs10,low5,low10,rsi2,rsi3,down3,connorsR3,wr2,wr10,candle_rev_trend,ibs_rsi2,turn_tue,fri_dip"]
import pandas as pd, numpy as np, quickopt as q
for P in MK:
    q.P=P; q.SIG.clear(); q.init(); V=pd.read_csv(f'res/quickval_{P}.csv'); V=V[V.PASS]; keys=list(q.G)
    for _,r in V.iterrows():
        c={k:(r[k].item() if hasattr(r[k],'item') else r[k]) for k in keys}
        a=q.run(c,'2012-01-01','2020-01-01'); b=q.run(c,'2020-01-01','2026-12-01')
        print(P,c['n'],c['exit'],f"2012-19 ${a[0]:.0f} dd{a[1]:.0f} n{a[2]} w{a[3]/max(a[2],1):.0%} | 2020-26 ${b[0]:.0f} dd{b[1]:.0f} n{b[2]} w{b[3]/max(b[2],1):.0%}",flush=True)
