# Daily-bar version of the signal-led DCA basket engine (eng2.run2), WORST-CASE intrabar order.
# Day i of an open basket: the adverse extreme comes first (LOW for a long, HIGH for a short): adds fill at their levels
# (or at the open on a gap), the basket stop (stopa*ATR from the average, as in eng2) is checked at that extreme
# before any TP; then TP (avg + tpa*ATR) counts only if the favourable extreme reaches the TP computed from the
# average BEFORE that day's adds; on such a day the smaller outcome is booked (high first: old lots exit at the old TP,
# the add orders never fill). tpmode=1: no TP on a day with adds (like eng2 on the add bar). Close-based exits (signal-off, max-hold days) at the close.
# A basket opens at the decision-day close when flat and sig!=0. Long coordinates u=bid, short u=-(bid+spread).
import numpy as np
from numba import njit

@njit(cache=True)
def runD(O, H, L, C, sig, addok, exL, exS, atr, s, e, stepa, stepm, lots, nextra, tpa, stopa, maxhold,
         cs, spr, slp_, cap, scl, addmode, yrec, tpmode):
    eq = cap; peak = cap; ddc = 0.0; ddl = 0.0; k = 0; d = 0
    px = np.zeros(12); lt = np.zeros(12)
    nxt = 0.0; stp = 0.0; tp = 0.0; sl = 0.0; t0 = 0; csb = cs; spread = 0.0; slip = 0.0
    nb = 0; nw = 0; blown = 0; nrec = 0
    for i in range(s, e):
        if k > 0:
            if d > 0:
                uo = O[i]; uh = H[i]; ul = L[i]; uc = C[i]
            else:
                uo = -(O[i] + spread); uh = -(L[i] + spread); ul = -(H[i] + spread); uc = -(C[i] + spread)
            tl = 0.0; ws = 0.0
            for j in range(k):
                tl += lt[j]; ws += lt[j] * px[j]
            avg0 = ws / tl; tl0 = tl; k0 = k
            closed = False; added = False
            for it in range(12):
                tl = 0.0; ws = 0.0
                for j in range(k):
                    tl += lt[j]; ws += lt[j] * px[j]
                avg = ws / tl
                stopl = avg - sl if sl > 0 else -1e18
                addl = nxt - spread if (k <= nextra and (addmode == 0 or addok[i] * d > 0) and stp > 0) else -1e18
                if stopl >= addl and ul <= stopl:
                    f = min(stopl, uo)
                    p = tl * csb * ((f - slip) - avg); eq += p
                    if p > 0: nw += 1
                    if nrec < yrec.shape[0]:
                        yrec[nrec, 0] = t0; yrec[nrec, 1] = i; yrec[nrec, 2] = p; yrec[nrec, 3] = k; nrec += 1
                    k = 0; closed = True
                    break
                elif addl > stopl and ul <= addl:
                    f = min(addl, uo)
                    px[k] = f + spread + slip; lt[k] = lots[k]; k += 1; added = True
                    stp *= stepm; nxt = px[k - 1] - stp
                else:
                    break
            if not closed:
                tl = 0.0; ws = 0.0
                for j in range(k):
                    tl += lt[j]; ws += lt[j] * px[j]
                avg = ws / tl
                wf = tl * csb * ((ul - slip) - avg)
                ddl = max(ddl, peak - (eq + wf))
                if eq + wf <= 0:
                    eq = 0.0; blown = 1; break
                cond = (avg0 + tp) if added else (avg + tp)
                if uh >= cond and not (added and tpmode == 1):
                    if added:  # low-then-high would pay more; book the smaller high-first outcome: old lots at the old TP, adds unfilled
                        p = tl0 * csb * ((avg0 + tp - slip) - avg0); k = k0
                    else:
                        f = max(avg + tp, uo); p = tl * csb * ((f - slip) - avg)
                    eq += p; nw += 1
                    if nrec < yrec.shape[0]:
                        yrec[nrec, 0] = t0; yrec[nrec, 1] = i; yrec[nrec, 2] = p; yrec[nrec, 3] = k; nrec += 1
                    k = 0; closed = True
                elif (exL[i] if d > 0 else exS[i]) or (maxhold > 0 and i - t0 >= maxhold):
                    p = tl * csb * ((uc - slip) - avg); eq += p
                    if p > 0: nw += 1
                    if nrec < yrec.shape[0]:
                        yrec[nrec, 0] = t0; yrec[nrec, 1] = i; yrec[nrec, 2] = p; yrec[nrec, 3] = k; nrec += 1
                    k = 0; closed = True
            if closed:
                if eq > peak: peak = eq
                ddc = max(ddc, peak - eq); ddl = max(ddl, peak - eq)
                if eq <= 0:
                    blown = 1; break
        # open a new basket at today's close
        if k == 0 and sig[i] != 0 and atr[i] > 0:
            d = 1 if sig[i] > 0 else -1
            spread = spr[i]; slip = slp_[i]; csb = cs * scl[i]
            stp = stepa * atr[i]; tp = tpa * atr[i]; sl = stopa * atr[i]; t0 = i
            uc = C[i] if d > 0 else -(C[i] + spread)
            px[0] = uc + spread + slip; lt[0] = lots[0]; k = 1; nb += 1; nxt = px[0] - stp
        if k > 0:
            uc = C[i] if d > 0 else -(C[i] + spread)
            tl = 0.0; fl = 0.0
            for j in range(k):
                fl += lt[j] * csb * ((uc - slip) - px[j])
            ddc = max(ddc, peak - (eq + fl)); ddl = max(ddl, peak - (eq + fl))
    fl = 0.0; isopen = 0
    if k > 0 and not blown:
        isopen = 1
        uc = C[e - 1] if d > 0 else -(C[e - 1] + spread)
        for j in range(k):
            fl += lt[j] * csb * ((uc - slip) - px[j])
    return eq + fl - cap, ddc, nb, nw, blown, isopen, nrec, ddl
