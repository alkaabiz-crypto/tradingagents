//+------------------------------------------------------------------+
//| DCA6_EA.mq5  -  tradingagents "10,000 AED" DCA mix (6 bots)      |
//| U USTEC %R5-90 calm, I US500 IBS long, T US500 IBS<0.1 all-day,  |
//| W US500 Turnaround Tuesday, D US500 2-signal dip (calm),         |
//| V USTEC VIX reversal quick. (Nov 30 2026: A removed, failed the  |
//| histdata DST re-test; D and V added. Mix drop $518, no losing yr)|
//| Same rules as research/dca-signal-bots (backtest) and            |
//| tradingagents-lab/dca_paper/dca_paper.py (paper).                |
//| Decisions at 15:56 New York (daylight saving handled in code),   |
//| from the 09:30-15:55 New York session bars of the M1 chart data. |
//| Each bot has its own magic number, own -$300 kill; all six       |
//| share a combined kill. No real money until the demo matches.     |
//| V needs yesterday's VIX: WebRequest to query1.finance.yahoo.com  |
//| (add it under Tools>Options>Expert Advisors>Allow WebRequest).   |
//+------------------------------------------------------------------+
#property copyright "tradingagents lab"
#property version   "2.00"
#include <Trade/Trade.mqh>

input group "Symbols (as in Market Watch; an 'm' suffix is tried automatically)"
input string InpUS500 = "US500";
input string InpUSTEC = "USTEC";
input group "Bots on/off"
input bool InpUseU = true, InpUseI = true, InpUseT = true, InpUseW = true, InpUseD = true, InpUseV = true;
input group "VIX for bot V (yesterday's close of ^VIX)"
input string InpVIXUrl = "https://query1.finance.yahoo.com/v8/finance/chart/%5EVIX?interval=1d&range=3mo";
input group "Risk"
input double   InpKillEachUSD     = 300;   // each bot stops at -this (closed + open P&L since start)
input double   InpKillCombinedUSD = 700;   // all six bots stop at -this together
input datetime InpStartDate = D'2026.12.01 00:00'; // P&L for the kill switches counts from here
input group "Time"
input int InpServerGMTOffset = 0;   // Exness MT5 server time is GMT+0
input group "Magic numbers"
input long InpMagicU = 52002, InpMagicI = 52003, InpMagicT = 52004, InpMagicW = 52005, InpMagicD = 52006, InpMagicV = 52007;

// ---------------- bot table ----------------
enum SigT { SIG_WR = 0, SIG_IBS = 1, SIG_TURNTUE = 2, SIG_DIP2 = 3, SIG_VIXREV = 4 };
#define NB 6
enum ExitT { EX_NONE = 0, EX_SIGOFF = 1, EX_5DAY = 2 };
struct Bot {
   string code; bool use; long magic; int symi;        // symi 0 = US500, 1 = USTEC
   int sig; int n; double thr;                          // %R lookback/threshold or IBS threshold
   bool both; bool dayWin; bool calm;                   // both directions? signal valid all day? calm filter?
   double step, stepm; int ne; double lots[4]; double tp, stop; int ex; bool addm;
   // state
   int dir; double stp, nxt, tpd, sld; datetime t0; bool killed; int sigToday; double atrDay;
};
Bot B[NB];
void Log(Bot &b, string msg);
void SaveState(Bot &b);
string SYM[2];
CTrade trade;
datetime lastDecisionDay = 0;
bool allKilled = false;
double trendSym[2] = {0, 0};   // sign(close - 200-day average) at the latest decision; 'addm' bots add only while it agrees

void SetBot(int k, string code, bool use, long magic, int symi, int sig, int n, double thr, bool both, bool dayWin, bool calm,
            double step, double stepm, int ne, double l0, double l1, double l2, double tp, double stop, int ex, bool addm) {
   B[k].code = code; B[k].use = use; B[k].magic = magic; B[k].symi = symi; B[k].sig = sig; B[k].n = n; B[k].thr = thr;
   B[k].both = both; B[k].dayWin = dayWin; B[k].calm = calm; B[k].step = step; B[k].stepm = stepm; B[k].ne = ne;
   B[k].lots[0] = l0; B[k].lots[1] = l1; B[k].lots[2] = l2; B[k].lots[3] = 0; B[k].tp = tp; B[k].stop = stop; B[k].ex = ex; B[k].addm = addm;
   B[k].dir = 0; B[k].stp = 0; B[k].nxt = 0; B[k].tpd = 0; B[k].sld = 0; B[k].t0 = 0; B[k].killed = false; B[k].sigToday = 0; B[k].atrDay = 0;
}

// ---------------- time: server -> New York (DST rule since 2007) ----------------
datetime NthSunday(int year, int mon, int nth) {
   MqlDateTime d; d.year = year; d.mon = mon; d.day = 1; d.hour = 0; d.min = 0; d.sec = 0;
   datetime t = StructToTime(d); MqlDateTime x; TimeToStruct(t, x);
   int add = (7 - x.day_of_week) % 7; return t + (add + 7 * (nth - 1)) * 86400;
}
bool NYisDST(datetime utc) {
   MqlDateTime d; TimeToStruct(utc, d);
   datetime s = NthSunday(d.year, 3, 2) + 7 * 3600;  // 2:00 EST = 07:00 UTC
   datetime e = NthSunday(d.year, 11, 1) + 6 * 3600; // 2:00 EDT = 06:00 UTC
   return utc >= s && utc < e;
}
datetime ToNY(datetime server) { datetime utc = server - InpServerGMTOffset * 3600; return utc - (NYisDST(utc) ? 4 : 5) * 3600; }
int MinOfDay(datetime t) { MqlDateTime d; TimeToStruct(t, d); return d.hour * 60 + d.min; }
datetime DayOf(datetime t) { return t - t % 86400; }
int DOW(datetime t) { MqlDateTime d; TimeToStruct(t, d); return d.day_of_week; }

// ---------------- daily cash-session bars (09:30-15:55 NY, M1) ----------------
struct Daily { int n; datetime day[]; double o[], h[], l[], c[]; };
bool BuildDaily(string sym, Daily &D) {
   MqlRates r[]; ArraySetAsSeries(r, false);
   int got = CopyRates(sym, PERIOD_M1, TimeCurrent() - 430 * 86400, TimeCurrent(), r);
   if(got < 100000) { PrintFormat("DCA6: only %d M1 bars of %s. Set Tools>Options>Charts>Max bars to Unlimited and scroll the M1 chart back ~14 months.", got, sym); if(got <= 0) return false; }
   D.n = 0; ArrayResize(D.day, 400); ArrayResize(D.o, 400); ArrayResize(D.h, 400); ArrayResize(D.l, 400); ArrayResize(D.c, 400);
   datetime cur = 0; int cnt = 0;
   for(int i = 0; i < got; i++) {
      datetime ny = ToNY(r[i].time); int m = MinOfDay(ny);
      if(m < 570 || m > 955) continue;                       // 09:30 .. 15:55 bars (bar 15:55 closes at 15:56)
      int w = DOW(ny); if(w == 0 || w == 6) continue;
      datetime dd = DayOf(ny);
      if(dd != cur) {
         if(cur != 0 && cnt >= 60) D.n++;
         if(D.n >= ArraySize(D.day) - 1) { int s = ArraySize(D.day) + 200; ArrayResize(D.day, s); ArrayResize(D.o, s); ArrayResize(D.h, s); ArrayResize(D.l, s); ArrayResize(D.c, s); }
         cur = dd; cnt = 0; D.day[D.n] = dd; D.o[D.n] = r[i].open; D.h[D.n] = r[i].high; D.l[D.n] = r[i].low;
      }
      cnt++; D.h[D.n] = MathMax(D.h[D.n], r[i].high); D.l[D.n] = MathMin(D.l[D.n], r[i].low); D.c[D.n] = r[i].close;
   }
   if(cur != 0 && cnt >= 60) D.n++;
   return D.n >= 260;
}
double ATR14(Daily &D, int i) { double s = 0; for(int k = i - 13; k <= i; k++) { double tr = MathMax(D.h[k] - D.l[k], MathMax(MathAbs(D.h[k] - D.c[k-1]), MathAbs(D.l[k] - D.c[k-1]))); s += tr; } return s / 14.0; }
double SMA(Daily &D, int i, int n) { double s = 0; for(int k = i - n + 1; k <= i; k++) s += D.c[k]; return s / n; }
bool Calm(Daily &D, int i) {   // ATR14/close below its 70th percentile of the last 252 days (pandas rank pct, average ties)
   int n = (int)MathMin(252, i - 14); if(n < 60) return false;
   double x = ATR14(D, i) / D.c[i]; double less = 0, eq = 0;
   for(int k = i - n + 1; k <= i; k++) { double v = ATR14(D, k) / D.c[k]; if(v < x) less++; else if(v == x) eq++; }
   return (less + (eq + 1) / 2.0) / n < 0.7;
}
double RSI(Daily &D, int i, int n) {   // Wilder-style EWM (alpha 1/n, adjust=False) over the whole series, like pandas
   double up = 0, dn = 0; double a = 1.0 / n;
   for(int k = 1; k <= i; k++) { double d = D.c[k] - D.c[k-1]; double u = d > 0 ? d : 0, w = d < 0 ? -d : 0;
      if(k == 1) { up = u; dn = w; } else { up = a * u + (1 - a) * up; dn = a * w + (1 - a) * dn; } }
   return dn == 0 ? 100.0 : 100.0 - 100.0 / (1.0 + up / dn);
}
int Dip2Count(Daily &D, int i, bool up) {   // how many of the 8 US500 dip signals fire (all long, need up-trend)
   if(!up) return 0; int n = 0;
   double hh = MathMax(D.h[i], D.h[i-1]), ll = MathMin(D.l[i], D.l[i-1]);
   if(hh > ll && (hh - D.c[i]) / (hh - ll) * -100.0 < -80) n++;                          // %R(2) < -80
   double ibs = D.h[i] > D.l[i] ? (D.c[i] - D.l[i]) / (D.h[i] - D.l[i]) : 0.5;
   if(ibs < 0.2) n++; if(ibs < 0.1) n++;                                                    // IBS < 0.2, IBS < 0.1
   double l5 = D.l[i-1]; for(int k = i - 5; k <= i - 1; k++) l5 = MathMin(l5, D.l[k]); if(D.c[i] <= l5) n++;   // 5-day low
   if(D.c[i] < D.c[i-1] && D.c[i-1] < D.c[i-2] && D.c[i-2] < D.c[i-3]) n++;               // 3 down closes
   if(DOW(D.day[i]) == 1 && D.c[i] < D.c[i-1]) n++;                                         // Monday down
   double r0 = RSI(D, i, 2), r1 = RSI(D, i - 1, 2), r2 = RSI(D, i - 2, 2);
   if(r0 < 10) n++;                                                                          // RSI(2) < 10
   if(r0 < r1 && r1 < r2 && r2 < 60 && r0 < 10) n++;                                        // Connors R3
   return n;
}
double VIXc[]; datetime VIXd[]; int VIXn = 0; datetime VIXloaded = 0;
bool LoadVIX() {   // daily ^VIX closes from Yahoo (WebRequest); keeps New York dates
   if(VIXloaded == DayOf(ToNY(TimeTradeServer())) && VIXn > 0) return true;
   char post[], res[]; string hdr;
   int code = WebRequest("GET", InpVIXUrl, "User-Agent: Mozilla/5.0\r\n", 10000, post, res, hdr);
   if(code != 200) { PrintFormat("DCA6: VIX download failed (%d). Allow WebRequest for https://query1.finance.yahoo.com in Tools>Options>Expert Advisors.", code); return false; }
   string js = CharArrayToString(res);
   int a = StringFind(js, "\"timestamp\":["), b = StringFind(js, "\"close\":[");
   if(a < 0 || b < 0) return false;
   string ts = StringSubstr(js, a + 13, StringFind(js, "]", a) - a - 13), cs = StringSubstr(js, b + 9, StringFind(js, "]", b) - b - 9);
   string T[], C[]; int nt = StringSplit(ts, ',', T), nc = StringSplit(cs, ',', C); if(nt != nc || nt < 12) return false;
   ArrayResize(VIXc, nt); ArrayResize(VIXd, nt); VIXn = 0;
   for(int k = 0; k < nt; k++) { if(C[k] == "null") continue; datetime u = (datetime)StringToInteger(T[k]);
      VIXd[VIXn] = DayOf(u - (NYisDST(u) ? 4 : 5) * 3600); VIXc[VIXn] = StringToDouble(C[k]); VIXn++; }
   VIXloaded = DayOf(ToNY(TimeTradeServer())); return VIXn >= 12;
}
bool VixReversal(datetime today) {   // VIX spiked (>1.15x its 10-day average) on day k-1, then fell >5% on day k; k = last VIX day before today
   if(!LoadVIX()) return false;
   int k = -1; for(int j = VIXn - 1; j >= 0; j--) if(VIXd[j] < today) { k = j; break; }
   if(k < 10) return false;
   double avg = 0; for(int j = k - 10; j <= k - 1; j++) avg += VIXc[j]; avg /= 10.0;
   return VIXc[k-1] / avg > 1.15 && VIXc[k] / VIXc[k-1] - 1.0 < -0.05;
}
int Signal(Bot &b, Daily &D, int i) {
   bool up = D.c[i] > SMA(D, i, 200), dn = D.c[i] < SMA(D, i, 200); int s = 0;
   if(b.sig == SIG_WR) {
      double hh = D.h[i], ll = D.l[i]; for(int k = i - b.n + 1; k <= i; k++) { hh = MathMax(hh, D.h[k]); ll = MathMin(ll, D.l[k]); }
      if(hh > ll) { double wr = (hh - D.c[i]) / (hh - ll) * -100.0; if(wr < -b.thr && up) s = 1; else if(wr > -(100 - b.thr) && dn) s = -1; }
   } else if(b.sig == SIG_IBS) {
      if(D.h[i] > D.l[i]) { double ibs = (D.c[i] - D.l[i]) / (D.h[i] - D.l[i]); if(ibs < b.thr && up) s = 1; }
   } else if(b.sig == SIG_TURNTUE) {
      if(DOW(D.day[i]) == 1 && D.c[i] < D.c[i-1] && up) s = 1;
   } else if(b.sig == SIG_DIP2) {
      if(Dip2Count(D, i, up) >= 2) s = 1;
   } else if(b.sig == SIG_VIXREV) {
      if(up && VixReversal(D.day[i])) s = 1;
   }
   if(!b.both && s < 0) s = 0;
   if(b.calm && s != 0 && !Calm(D, i)) s = 0;
   return s;
}

// ---------------- positions of one bot ----------------
int Count(Bot &b, double &lots, double &avg) {
   int n = 0; lots = 0; double ws = 0;
   for(int p = PositionsTotal() - 1; p >= 0; p--) {
      ulong tk = PositionGetTicket(p); if(!PositionSelectByTicket(tk)) continue;
      if(PositionGetInteger(POSITION_MAGIC) != b.magic) continue;
      double v = PositionGetDouble(POSITION_VOLUME); n++; lots += v; ws += v * PositionGetDouble(POSITION_PRICE_OPEN);
   }
   avg = lots > 0 ? ws / lots : 0; return n;
}
void CloseAll(Bot &b, string why) {
   for(int p = PositionsTotal() - 1; p >= 0; p--) {
      ulong tk = PositionGetTicket(p); if(!PositionSelectByTicket(tk)) continue;
      if(PositionGetInteger(POSITION_MAGIC) != b.magic) continue;
      trade.SetExpertMagicNumber(b.magic); trade.PositionClose(tk);
   }
   Log(b, "CLOSE " + why); b.dir = 0; SaveState(b);
}
double Profit(Bot &b) {   // closed since start + open
   double s = 0; HistorySelect(InpStartDate, TimeCurrent() + 86400);
   for(int i = HistoryDealsTotal() - 1; i >= 0; i--) { ulong d = HistoryDealGetTicket(i); if(HistoryDealGetInteger(d, DEAL_MAGIC) != b.magic) continue;
      s += HistoryDealGetDouble(d, DEAL_PROFIT) + HistoryDealGetDouble(d, DEAL_SWAP) + HistoryDealGetDouble(d, DEAL_COMMISSION); }
   for(int p = PositionsTotal() - 1; p >= 0; p--) { ulong tk = PositionGetTicket(p); if(!PositionSelectByTicket(tk)) continue;
      if(PositionGetInteger(POSITION_MAGIC) == b.magic) s += PositionGetDouble(POSITION_PROFIT) + PositionGetDouble(POSITION_SWAP); }
   return s;
}
bool Open(Bot &b, int dir, double lot, string why) {
   string sym = SYM[b.symi]; double mn = SymbolInfoDouble(sym, SYMBOL_VOLUME_MIN), st = SymbolInfoDouble(sym, SYMBOL_VOLUME_STEP);
   lot = MathMax(mn, MathRound(lot / st) * st);
   trade.SetExpertMagicNumber(b.magic);
   bool ok = dir > 0 ? trade.Buy(lot, sym, 0, 0, 0, "DCA6 " + b.code) : trade.Sell(lot, sym, 0, 0, 0, "DCA6 " + b.code);
   Log(b, StringFormat("%s %s %.2f %s -> %s", dir > 0 ? "BUY" : "SELL", sym, lot, why, ok ? "ok" : "FAILED " + IntegerToString(trade.ResultRetcode())));
   return ok;
}
double LastFill(Bot &b) { datetime t = 0; double px = 0;
   for(int p = PositionsTotal() - 1; p >= 0; p--) { ulong tk = PositionGetTicket(p); if(!PositionSelectByTicket(tk)) continue;
      if(PositionGetInteger(POSITION_MAGIC) != b.magic) continue; datetime pt = (datetime)PositionGetInteger(POSITION_TIME);
      if(pt >= t) { t = pt; px = PositionGetDouble(POSITION_PRICE_OPEN); } }
   return px; }

// ---------------- state persistence (survives restarts) ----------------
string GV(Bot &b, string k) { return "DCA6_" + IntegerToString(b.magic) + "_" + k; }
void SaveState(Bot &b) { GlobalVariableSet(GV(b, "dir"), b.dir); GlobalVariableSet(GV(b, "stp"), b.stp); GlobalVariableSet(GV(b, "nxt"), b.nxt);
   GlobalVariableSet(GV(b, "tpd"), b.tpd); GlobalVariableSet(GV(b, "sld"), b.sld); GlobalVariableSet(GV(b, "t0"), (double)b.t0);
   GlobalVariableSet(GV(b, "killed"), b.killed ? 1 : 0); GlobalVariableSet(GV(b, "sig"), b.sigToday); GlobalVariableSet(GV(b, "atr"), b.atrDay); }
void LoadState(Bot &b) { if(!GlobalVariableCheck(GV(b, "dir"))) return; b.dir = (int)GlobalVariableGet(GV(b, "dir")); b.stp = GlobalVariableGet(GV(b, "stp"));
   b.nxt = GlobalVariableGet(GV(b, "nxt")); b.tpd = GlobalVariableGet(GV(b, "tpd")); b.sld = GlobalVariableGet(GV(b, "sld"));
   b.t0 = (datetime)GlobalVariableGet(GV(b, "t0")); b.killed = GlobalVariableGet(GV(b, "killed")) > 0; b.sigToday = (int)GlobalVariableGet(GV(b, "sig")); b.atrDay = GlobalVariableGet(GV(b, "atr")); }
void Log(Bot &b, string msg) {
   string line = TimeToString(TimeCurrent(), TIME_DATE | TIME_SECONDS) + "," + b.code + "," + msg; Print("DCA6 ", line);
   int f = FileOpen("DCA6_log.csv", FILE_READ | FILE_WRITE | FILE_CSV | FILE_ANSI | FILE_SHARE_READ, ',');
   if(f != INVALID_HANDLE) { FileSeek(f, 0, SEEK_END); FileWriteString(f, line + "\r\n"); FileClose(f); }
}

// ---------------- daily decision at 15:56 New York ----------------
void StartBasket(Bot &b, string why) {
   if(b.atrDay <= 0) return;
   if(Open(b, b.sigToday, b.lots[0], why)) {
      b.dir = b.sigToday; b.stp = b.step * b.atrDay; b.tpd = b.tp * b.atrDay; b.sld = b.stop * b.atrDay; b.t0 = TimeCurrent();
      double f = LastFill(b); b.nxt = b.dir > 0 ? f - b.stp : f + b.stp; SaveState(b);
   }
}
void Decide() {
   Daily D[2]; bool ok[2]; ok[0] = BuildDaily(SYM[0], D[0]); ok[1] = BuildDaily(SYM[1], D[1]);
   for(int s = 0; s < 2; s++) if(ok[s]) { int i = D[s].n - 1; double a = SMA(D[s], i, 200); trendSym[s] = D[s].c[i] > a ? 1 : (D[s].c[i] < a ? -1 : 0); GlobalVariableSet("DCA6_trend" + IntegerToString(s), trendSym[s]); }
   for(int k = 0; k < NB; k++) {
      Bot b = B[k]; if(!b.use || b.killed || allKilled) continue;
      int s = b.symi; if(!ok[s]) { Log(b, "no daily data, skipped"); continue; }
      int i = D[s].n - 1; if(DayOf(D[s].day[i]) != DayOf(ToNY(TimeTradeServer()))) { Log(b, "today's session not in data (holiday?), skipped"); continue; }
      double lots, avg; int cnt = Count(b, lots, avg);
      // signal-off exit: long closes when today's close is above yesterday's high, short when below yesterday's low
      if(cnt > 0 && b.ex == EX_SIGOFF) {
         if((b.dir > 0 && D[s].c[i] > D[s].h[i-1]) || (b.dir < 0 && D[s].c[i] < D[s].l[i-1])) { CloseAll(b, "signal-off exit"); cnt = 0; }
      }
      b.sigToday = Signal(b, D[s], i); double atr = ATR14(D[s], i);
      Log(b, StringFormat("decision close=%.2f atr=%.2f signal=%d open_orders=%d", D[s].c[i], atr, b.sigToday, cnt));
      b.atrDay = atr;
      if(cnt == 0 && b.sigToday != 0) StartBasket(b, "first order");
      B[k] = b; SaveState(B[k]);
   }
}
// ---------------- per-tick basket management ----------------
void Manage(Bot &b) {
   double lots, avg; int cnt = Count(b, lots, avg); if(cnt == 0) { if(b.dir != 0) { b.dir = 0; SaveState(b); } return; }
   string sym = SYM[b.symi]; double bid = SymbolInfoDouble(sym, SYMBOL_BID), ask = SymbolInfoDouble(sym, SYMBOL_ASK);
   if(b.ex == EX_5DAY && b.t0 > 0) {
      int bars = iBarShift(sym, PERIOD_M1, b.t0, false); if(bars >= 7200) { CloseAll(b, "5-day cap"); return; }
   }
   if(b.dir > 0) {
      if(b.sld > 0 && bid <= avg - b.sld) { CloseAll(b, "basket stop"); return; }
      if(cnt <= b.ne && ask <= b.nxt && b.stp > 0 && (!b.addm || trendSym[b.symi] > 0)) {
         if(Open(b, 1, b.lots[cnt], "add " + IntegerToString(cnt))) { b.stp *= b.stepm; b.nxt = LastFill(b) - b.stp; SaveState(b); }
         return;
      }
      if(bid >= avg + b.tpd) { CloseAll(b, "take profit"); return; }
   } else if(b.dir < 0) {
      if(b.sld > 0 && ask >= avg + b.sld) { CloseAll(b, "basket stop"); return; }
      if(cnt <= b.ne && bid >= b.nxt && b.stp > 0 && (!b.addm || trendSym[b.symi] < 0)) {
         if(Open(b, -1, b.lots[cnt], "add " + IntegerToString(cnt))) { b.stp *= b.stepm; b.nxt = LastFill(b) + b.stp; SaveState(b); }
         return;
      }
      if(ask <= avg - b.tpd) { CloseAll(b, "take profit"); return; }
   }
}

int OnInit() {
   string want[2]; want[0] = InpUS500; want[1] = InpUSTEC;
   for(int s = 0; s < 2; s++) { SYM[s] = ""; if(SymbolSelect(want[s], true)) SYM[s] = want[s]; else if(SymbolSelect(want[s] + "m", true)) SYM[s] = want[s] + "m"; }
   if(SYM[0] == "" || SYM[1] == "") { Alert("DCA6: US500 or USTEC not found in Market Watch. Check the symbol inputs."); return INIT_PARAMETERS_INCORRECT; }
   //       code use     magic     sym sig         n  thr  both  dayWin calm  step  stepm ne  lot0  lot1  lot2  tp   stop ex         addm
   SetBot(0, "U", InpUseU, InpMagicU, 1, SIG_WR,      5, 90,  false, true,  true, 0.60, 1.0, 1, 0.05, 0.10, 0.00, 0.3, 1.5, EX_NONE,   true);
   SetBot(1, "I", InpUseI, InpMagicI, 0, SIG_IBS,     0, 0.2, false, false, false,0.25, 1.5, 2, 0.14, 0.14, 0.14, 0.5, 0.0, EX_SIGOFF, false);
   SetBot(2, "T", InpUseT, InpMagicT, 0, SIG_IBS,     0, 0.1, false, true,  false,0.40, 1.0, 1, 0.14, 0.28, 0.00, 0.5, 3.0, EX_5DAY,   true);
   SetBot(3, "W", InpUseW, InpMagicW, 0, SIG_TURNTUE, 0, 0,   false, true,  false,0.60, 1.0, 1, 0.14, 0.28, 0.00, 0.5, 3.0, EX_5DAY,   true);
   SetBot(4, "D", InpUseD, InpMagicD, 0, SIG_DIP2,    0, 0,   false, false, true, 0.40, 1.5, 1, 0.14, 0.28, 0.00, 0.5, 3.0, EX_SIGOFF, true);
   SetBot(5, "V", InpUseV, InpMagicV, 1, SIG_VIXREV,  0, 0,   false, false, false,0.10, 1.5, 2, 0.05, 0.05, 0.05, 0.15,3.0, EX_SIGOFF, true);
   for(int k = 0; k < NB; k++) LoadState(B[k]);
   for(int s = 0; s < 2; s++) if(GlobalVariableCheck("DCA6_trend" + IntegerToString(s))) trendSym[s] = GlobalVariableGet("DCA6_trend" + IntegerToString(s));
   allKilled = GlobalVariableCheck("DCA6_allkilled") && GlobalVariableGet("DCA6_allkilled") > 0;
   trade.SetDeviationInPoints(50); trade.SetTypeFillingBySymbol(SYM[0]);
   EventSetTimer(15);
   PrintFormat("DCA6 ready: %s / %s, server GMT%+d, New York now %s", SYM[0], SYM[1], InpServerGMTOffset, TimeToString(ToNY(TimeTradeServer())));
   return INIT_SUCCEEDED;
}
void OnDeinit(const int r) { EventKillTimer(); }
void Tick() {
   if(allKilled) return;
   // kill switches
   double tot = 0;
   for(int k = 0; k < NB; k++) { if(!B[k].use) continue; double p = Profit(B[k]); tot += p;
      if(!B[k].killed && p <= -InpKillEachUSD) { CloseAll(B[k], StringFormat("KILL %.2f", p)); B[k].killed = true; SaveState(B[k]); } }
   if(tot <= -InpKillCombinedUSD) { for(int k = 0; k < NB; k++) { CloseAll(B[k], StringFormat("COMBINED KILL %.2f", tot)); B[k].killed = true; SaveState(B[k]); }
      allKilled = true; GlobalVariableSet("DCA6_allkilled", 1); Alert("DCA6: combined kill switch hit, all bots stopped."); return; }
   // decision once per New York day, from 15:56 to 15:59 (the backtest allows the first order within 5 minutes of 15:56)
   datetime ny = ToNY(TimeTradeServer()); int m = MinOfDay(ny); int w = DOW(ny);
   if(w >= 1 && w <= 5 && m >= 956 && m < 960 && DayOf(ny) != lastDecisionDay) { lastDecisionDay = DayOf(ny); Decide(); }
   // day-window bots (U, T, W; D and V are once-a-day): a basket that closed after the decision may reopen while the signal holds, until the next decision
   for(int k = 0; k < NB; k++) {
      if(!B[k].use || B[k].killed || !B[k].dayWin || B[k].sigToday == 0) continue;
      double lots, avg; if(Count(B[k], lots, avg) > 0) continue;
      StartBasket(B[k], "reopen (signal still on)");
   }
   for(int k = 0; k < NB; k++) if(B[k].use && !B[k].killed) Manage(B[k]);
}
void OnTick() { Tick(); }
void OnTimer() { Tick(); }
//+------------------------------------------------------------------+
