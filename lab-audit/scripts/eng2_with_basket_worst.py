# Signal-led DCA basket engine on 1-min bid bars. Exit-side coordinates: long u=bid, short u=-(bid+spread).
# A basket opens at bar open when flat and sig!=0 and allow. Adds every `step` (ATR mult, grows by stepm) against the
# average, up to nextra extra orders, only while addok. Exits: TP from average (ATR mult), basket stop from average
# (ATR mult, 0=none), maxhold minutes, or exitf flag (signal-off exit at bar open). Same-bar conflicts resolve adversely.
import numpy as np
from numba import njit

@njit(cache=True)
def run2(o, h, l, c, sig, allow, addok, exitL, exitS, atr, s, e, stepa, stepm, lots, nextra, tpa, stopa, maxhold,
        cs, spread, slip, cap, rec, addmode, stepabs, trla, tptra, nblock, nexit):
    eq = cap; peak = cap; maxdd = 0.0; k = 0; d = 0
    px = np.zeros(12); lt = np.zeros(12); bbest = 0.0; trl = 0.0; tpt = 0.0; tpon = False; tpbest = 0.0
    bmin = 0.0; nxt = 0.0; stp = 0.0; tp = 0.0; slp = 0.0; t0 = 0
    nb = 0; nw = 0; blown = 0; nrec = 0
    for i in range(s, e):
        if k == 0:
            if not allow[i] or sig[i] == 0 or atr[i] <= 0 or nblock[i]:
                continue
            d = 1 if sig[i] > 0 else -1
            stp = stepabs if stepabs > 0 else stepa * atr[i]; tp = tpa * atr[i]; slp = stopa * atr[i]; t0 = i; trl = trla * atr[i]; tpt = tptra * atr[i]
        if d > 0:
            uo = o[i]; uh = h[i]; ul = l[i]; uc = c[i]
        else:
            uo = -(o[i] + spread); uh = -(l[i] + spread); ul = -(h[i] + spread); uc = -(c[i] + spread)
        if k == 0:
            nb += 1; bmin = 0.0; k = 1; px[0] = uo + spread + slip; lt[0] = lots[0]
            nxt = px[0] - stp; bbest = uo; tpon = False
        else:
            # forced exits at bar open
            if nexit[i] or (exitL[i] if d > 0 else exitS[i]) or (maxhold > 0 and i - t0 >= maxhold):
                tl = 0.0; ws = 0.0
                for j in range(k):
                    tl += lt[j]; ws += lt[j] * px[j]
                p = tl * cs * ((uo - slip) - ws / tl); eq += p
                if p > 0: nw += 1
                if nrec < rec.shape[0]:
                    rec[nrec, 0] = t0; rec[nrec, 1] = i; rec[nrec, 2] = p; rec[nrec, 3] = k; rec[nrec, 4] = min(bmin, p); nrec += 1
                k = 0
                if eq > peak: peak = eq
                maxdd = max(maxdd, peak - eq)
                if eq <= 0:
                    blown = 1; break
                continue
        closed = False; added = False
        for it in range(12):
            tl = 0.0; ws = 0.0
            for j in range(k):
                tl += lt[j]; ws += lt[j] * px[j]
            avg = ws / tl
            stopl = avg - slp if slp > 0 else -1e18
            if trl > 0 and bbest - trl > stopl: stopl = bbest - trl
            if tpon and tpbest - tpt > stopl: stopl = tpbest - tpt
            addl = nxt - spread if (k <= nextra and (addmode == 0 or addok[i] * d > 0) and stp > 0 and not nblock[i]) else -1e18
            if stopl >= addl and ul <= stopl:
                f = min(stopl, uo)
                p = tl * cs * ((f - slip) - avg); eq += p
                if p > 0: nw += 1
                if nrec < rec.shape[0]:
                    rec[nrec, 0] = t0; rec[nrec, 1] = i; rec[nrec, 2] = p; rec[nrec, 3] = k; rec[nrec, 4] = min(bmin, p); nrec += 1
                k = 0; closed = True
                break
            elif addl > stopl and ul <= addl:
                f = min(addl, uo)
                px[k] = f + spread + slip; lt[k] = lots[k]; k += 1; added = True
                stp *= stepm; nxt = px[k - 1] - stp
            else:
                break
        if closed:
            if eq > peak: peak = eq
            maxdd = max(maxdd, peak - eq)
            if eq <= 0:
                blown = 1; break
            continue
        tl = 0.0; ws = 0.0
        for j in range(k):
            tl += lt[j]; ws += lt[j] * px[j]
        avg = ws / tl
        wf = tl * cs * ((ul - slip) - avg)
        if wf < bmin: bmin = wf
        maxdd = max(maxdd, peak - (eq + wf))
        if eq + wf <= 0:
            eq = 0.0; blown = 1; break
        # take profit (only if the bar's low did not already touch an add level this bar: handled since adds came first)
        if uh > bbest: bbest = uh
        if tpt > 0:
            if (not added) and (not tpon) and uh >= avg + tp:
                tpon = True; tpbest = uh
            elif tpon and uh > tpbest:
                tpbest = uh
            continue
        if (not added) and uh >= avg + tp:
            f = max(avg + tp, uo)
            p = tl * cs * ((f - slip) - avg); eq += p
            nw += 1
            if nrec < rec.shape[0]:
                rec[nrec, 0] = t0; rec[nrec, 1] = i; rec[nrec, 2] = p; rec[nrec, 3] = k; rec[nrec, 4] = min(bmin, p); nrec += 1
            k = 0
            if eq > peak: peak = eq
    fl = 0.0; isopen = 0
    if k > 0 and not blown:
        isopen = 1
        if d > 0: uc = c[e - 1]
        else: uc = -(c[e - 1] + spread)
        for j in range(k):
            fl += lt[j] * cs * ((uc - slip) - px[j])
    return eq + fl - cap, maxdd, nb, nw, blown, isopen, nrec
