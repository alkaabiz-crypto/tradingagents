# Independent re-check of the 4 tradingagents US500 DCA bots (rules as in dca_paper.py BOTS, Nov 29 22:40 UTC).
# Own data load (histdata SPXUSD, NY local time with DST), own daily bars, own signals, own engine (eng.py), today's-price sizing.
import sys, numpy as np, pandas as pd
sys.path.insert(0, '/home/user/aud'); sys.path.insert(0, '/home/user/aud/indep')
from load import load_hd
from eng import basket
import os
MKT = os.environ.get('MKT', 'SPXUSD')
X = load_hd(MKT); X = X['2011-06-01':]
t = X.index; ny = t.tz_localize('UTC').tz_convert('America/New_York'); mm = (ny.hour * 60 + ny.minute).values
o, h, l, c = (X[k].values.astype(np.float64) for k in 'ohlc')
nyd = ny.tz_localize(None).normalize()
# daily decision bar: 09:30 .. 15:55 bars (the 15:55 bar closes at 15:56), decision at the first bar opening >= 15:56
k = (mm >= 570) & (mm <= 955)
D = pd.DataFrame({'o': o[k], 'h': h[k], 'l': l[k], 'c': c[k], 'd': nyd[k]}).groupby('d').agg(O=('o', 'first'), H=('h', 'max'), L=('l', 'min'), C=('c', 'last'), n=('c', 'size'))
D = D[(D.n >= 60) & (D.index.dayofweek < 5)]
# decision bar index = first minute bar with NY time >= 15:56 on that date
pos = pd.Series(np.arange(len(t)), index=t)
dec = []
for d in D.index:
    a = np.searchsorted(t.values, (pd.Timestamp(d) + pd.Timedelta(hours=15, minutes=56)).tz_localize('America/New_York').tz_convert('UTC').tz_localize(None).to_datetime64())
    dec.append(a)
D['dec'] = dec
D['dec_ok'] = [(a < len(t)) and (t[a] - (pd.Timestamp(d) + pd.Timedelta(hours=15, minutes=56)).tz_localize('America/New_York').tz_convert('UTC').tz_localize(None)) < pd.Timedelta(minutes=5) for a, d in zip(D.dec, D.index)]
C_, H_, L_ = D.C, D.H, D.L
tr = pd.concat([H_ - L_, (H_ - C_.shift()).abs(), (L_ - C_.shift()).abs()], axis=1).max(axis=1)
D['atr'] = tr.rolling(14).mean(); s200 = C_.rolling(200).mean(); D['trend'] = np.sign(C_ - s200)
D['ibs'] = (C_ - L_) / (H_ - L_)
hh2 = H_.rolling(2).max(); ll2 = L_.rolling(2).min(); D['wr2'] = (hh2 - C_) / (hh2 - ll2) * -100
ll5 = L_.rolling(5).min().shift(); hh5 = H_.rolling(5).max().shift(); D['lo5'] = C_ <= ll5; D['hi5'] = C_ >= hh5
hh5w = H_.rolling(5).max(); ll5w = L_.rolling(5).min(); D['wr5'] = (hh5w - C_) / (hh5w - ll5w) * -100
D['calm'] = ((D.atr / C_).rolling(252, min_periods=60).rank(pct=True) < 0.7)
D['exL'] = C_ > H_.shift(); D['exS'] = C_ < L_.shift()
D = D.dropna(subset=['atr'])
D = D[D.index >= '2012-01-01']
up = D.trend > 0; dn = D.trend < 0
SIG = {
    'ibs': np.where((D.ibs < 0.2) & up, 1, 0),
    'ibs10': np.where((D.ibs < 0.1) & up, 1, 0),
    'low5': np.where(D.lo5 & up, 1, np.where(D.hi5 & dn, -1, 0)),
    'wr5_90calm': np.where(D.calm & (D.wr5 < -90) & up, 1, 0),
    'wr80calm': np.where(D.calm & (D.wr2 < -80) & up, 1, np.where(D.calm & (D.wr2 > -20) & dn, -1, 0)),
}
BOTS = {
    'US500 5-day-low DCA':       dict(sig='low5', step=0.25, stepm=1.0, lots=[0.14, 0.21], tp=0.3, stop=0.0, exit='5day', win='once', addm=1),
    'USTEC %R5-90 calm DCA':     dict(sig='wr5_90calm', step=0.6, stepm=1.0, lots=[0.05, 0.10], tp=0.3, stop=1.5, exit='none', win='day', addm=1),
    'A  %R2-80 calm DCA':        dict(sig='wr80calm', step=0.15, stepm=1.0, lots=[0.14, 0.21, 0.32], tp=0.5, stop=3.0, exit='sigoff', win='once', addm=0),
    'B  %R2-80 calm 5-day DCA':  dict(sig='wr80calm', step=0.6, stepm=1.5, lots=[0.14, 0.28], tp=0.5, stop=3.0, exit='5day', win='once', addm=0),
    'IBS long DCA':              dict(sig='ibs', step=0.25, stepm=1.5, lots=[0.14, 0.14, 0.14], tp=0.5, stop=0.0, exit='sigoff', win='once', addm=0),
    'IBS<0.1 all-day DCA':       dict(sig='ibs10', step=0.4, stepm=1.0, lots=[0.14, 0.28], tp=0.5, stop=3.0, exit='5day', win='day', addm=1),
}
SPREAD, SLIP = (1.12, 0.30) if MKT == 'NSXUSD' else (0.40, 0.10)
decs = D.dec.values; dok = D.dec_ok.values; atr = D.atr.values; trn = D.trend.values; exL = D.exL.values; exS = D.exS.values
P_NOW = c[-1]
# trend sign valid at each minute = trend of the latest decision at/before it
dec_of_bar = np.searchsorted(decs, np.arange(len(t)), side='right') - 1
AOK = {(0, 1): np.ones(len(t), np.bool_), (0, -1): np.ones(len(t), np.bool_), (1, 1): trn[np.clip(dec_of_bar, 0, None)] > 0, (1, -1): trn[np.clip(dec_of_bar, 0, None)] < 0}
def run(b):
    s = SIG[b['sig']]; out = []; busy = -1
    lots = np.array(b['lots'], float)
    for j in range(len(D)):
        if s[j] == 0 or not dok[j]: continue
        d = int(s[j]); e0 = decs[j]; e1 = decs[j + 1] if j + 1 < len(D) else len(t)
        cand = range(e0, min(e0 + 5, e1)) if b['win'] == 'once' else range(e0, e1)
        e = next((i for i in cand if i > busy), None)
        while e is not None:
            # forced exit: first later decision whose day closes beyond the prior high/low (signal-off)
            xi = -1
            if b['exit'] == 'sigoff':
                for q in range(j + 1, len(D)):
                    if decs[q] > e and ((exL[q] if d > 0 else exS[q])): xi = decs[q]; break
            mb = 7200 if b['exit'] == '5day' else 0
            addok = AOK[(b['addm'], d)]
            xb, p, w, n = basket(o, h, l, c, e, d, atr[j], SPREAD, SLIP, 1.0, lots, b['step'], b['stepm'], b['stop'], False, b['tp'], xi, mb, addok, 0)
            f = P_NOW / c[e]
            out.append((t[e], t[xb] if xb >= 0 else t[-1], d, p, w, p * f, w * f, n))
            busy = xb if xb >= 0 else len(t)
            if b['win'] != 'day': break
            e = next((i for i in range(busy + 1, e1)), None) if busy + 1 < e1 else None
    return pd.DataFrame(out, columns=['t0', 't1', 'd', 'pnl', 'worst', 'spnl', 'sworst', 'n'])
def stats(R, a, b_, col='spnl', wcol='sworst'):
    x = R[(R.t0 >= a) & (R.t0 < b_)].sort_values('t1')
    eq = x[col].cumsum().values; prev = np.r_[0, eq[:-1]]; peak = np.maximum.accumulate(np.r_[0, eq])[:-1]
    dd = min(0, (prev + x[wcol].values - peak).min(), (eq - np.maximum.accumulate(np.r_[0, eq])[1:]).min())
    yrs = (pd.Timestamp(b_) - pd.Timestamp(a)).days / 365.25 if b_ < '2026-11-14' else (pd.Timestamp('2026-11-13') - pd.Timestamp(a)).days / 365.25
    return x[col].sum(), x[col].sum() / yrs, dd, len(x), (x[col] > 0).mean() * 100
if __name__ == '__main__':
    allR = {}
    for nm, b in BOTS.items():
        if ('USTEC' in nm) != (MKT == 'NSXUSD'): continue
        R = run(b); allR[nm] = R
        p1 = stats(R, '2012-01-01', '2024-01-01'); p2 = stats(R, '2024-01-01', '2026-12-01')
        r1 = stats(R, '2012-01-01', '2024-01-01', 'pnl', 'worst')
        print(f'{nm}: 2012-23 today-px ${p1[1]:+.0f}/yr drop ${p1[2]:.0f} ({p1[3]} baskets, {p1[4]:.0f}% won) [raw px drop ${r1[2]:.0f}] | 2024+ ${p2[1]:+.0f}/yr drop ${p2[2]:.0f} ({p2[3]}, {p2[4]:.0f}% won)')
        print('   by year:', R.groupby(R.t1.dt.year).spnl.sum().round(0).astype(int).to_dict())
        for sm in (2.0,):
            pass
    pd.to_pickle(allR, f'/home/user/aud/indep/ta_res_{MKT}.pkl')
