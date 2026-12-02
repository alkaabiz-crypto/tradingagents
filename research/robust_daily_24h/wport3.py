import wsearch as W, wport2 as P, sys
want=[(('wr',10,80),None,tp,3.0,'sigoff','once') for tp in (0.3,0.5,0.8)]+[(('rsi',3,25),None,tp,3.0,'sigoff','once') for tp in (0.3,0.5)]+[(('lowN',5),None,0.5,3.0,'sigoff','once'),(('wr',10,80),None,0.5,3.0,'none','once'),(('wr',10,80),None,0.3,3.0,'none','once')]
for c in want:
    i=W.GRID.index(c); R=P.port(i,'natural'); s=[W.stats(R,a,b) for a,b in W.ERAS]; y=R.groupby(R.date.dt.year).pnl.sum()
    print(i,c,s,'lose',(y<0).sum(),flush=True)
