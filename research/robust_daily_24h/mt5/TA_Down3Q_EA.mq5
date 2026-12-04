//+------------------------------------------------------------------+
//| TA_Down3Q_EA.mq5 - tradingagents "3-down quick, split exit"      |
//| SHADOW / DEMO ONLY. Separate from the day-trader-skill EAs.      |
//|                                                                  |
//| Rules copied from tradingagents-lab/robust_dip_paper/            |
//| robust_dip_paper.py (rules 'down3q' and 'down3') and README      |
//| "Split exit (half size TP 0.3 + half size TP 0.8)":              |
//|                                                                  |
//|  Daily bar  each index's cash session in its own local time,     |
//|             built from the CFD's M30 bars (days with fewer than  |
//|             60% of the bars are skipped):                        |
//|               US500/USTEC 09:30-16:00 New York                   |
//|               GER40, FR40 09:00-17:30 Frankfurt/Paris            |
//|               UK100       08:00-16:30 London                     |
//|               JP225       09:00-15:30 Tokyo                      |
//|               AUS200      10:00-16:00 Sydney                     |
//|               HK50        09:30-16:00 Hong Kong                  |
//|  Signal     3 down closes in a row (close < previous close today,|
//|             yesterday and the day before) AND close above its    |
//|             200-day average of closes.                           |
//|  Entry      at the cash close (first tick at/after it, give up   |
//|             after InpEntryWinMin minutes): TWO separate orders,  |
//|             each ~InpNotional USD (at least the minimum lot):    |
//|               A: take profit +0.3 ATR14, stop -3 ATR14           |
//|               B: take profit +0.8 ATR14, stop -3 ATR14           |
//|             ATR14 = 14-day average true range of the cash-       |
//|             session bars, fixed at entry. TP and stop are held   |
//|             at the broker. No other exit, no adds.               |
//|  Per order  no new entry while that order is open, and none on   |
//|             a day when it closed (as the paper code).            |
//|  Kill       all orders of this EA: P&L since InpStartDate falls  |
//|             InpKillUSD below its closed peak -> close all, stop. |
//| Magic numbers 81000 + index*10 + 3 (TP 0.3) / + 8 (TP 0.8).      |
//| v1.10 (Dec 4, run 3 round 12): if an index's MINIMUM lot is worth |
//|   more than InpSingleRatio x InpNotional (Exness: US500 0.14 lot  |
//|   ~$1,020, USTEC 0.05 lot ~$1,250), the split would double the    |
//|   risk, so that index opens ONE min-lot order instead: TP 0.4 ATR,|
//|   stop 3 ATR (magic + 4). Tests at min lots: worst drop $367/$274/|
//|   $137/$144 (1990-2011/2012-19/2020-23/2024+) vs $474/$544/$190/  |
//|   $216 for the plain split.                                        |
//| v1.11: if the min lot is worth more than InpSkipRatio x InpNotional|
//|   (default 3 x $500 = $1,500; Exness DE30 ~$2,000) the index is    |
//|   SKIPPED: at ~$2,000 per order GER40 alone dropped $323-366 in    |
//|   tests. Python re-test at real min lots (US500 $1,020, USTEC/JP225|
//|   $1,250 single TP 0.4; GER40 off; others $500 split): +$105/$101/ |
//|   $160/$236 per yr, drops $336/$285/$108/$133.                      |
//|   Skip ratio 3.5 ($1,750): USTEC min lot reached $1,500 in Nov 2026, |
//|   3.0 would skip USTEC at high prices; GER40 (~$1,960+) still off.   |
//| Not financial advice.                                            |
//+------------------------------------------------------------------+
#property copyright "tradingagents lab"
#property version   "1.11"
#include <Trade/Trade.mqh>

input group "Markets (blank = off). Several names may be given, separated by |"
input string   InpUS500  = "US500|SPX500|US500Cash";
input string   InpUSTEC  = "USTEC|NAS100|US100";
input string   InpGER40  = "DE30|GER40|DE40|GER30";
input string   InpUK100  = "UK100|FTSE100";
input string   InpJP225  = "JP225|JPN225|NIKKEI225";
input string   InpFR40   = "FR40|FRA40|CAC40";
input string   InpAUS200 = "AUS200|AU200";
input string   InpHK50   = "HK50|HSI50";
input group "Rules (frozen)"
input int      InpDownDays  = 3;
input int      InpSMA       = 200;
input int      InpATRDays   = 14;
input double   InpTP_A      = 0.3;
input double   InpTP_B      = 0.8;
input double   InpStopATR   = 3.0;
input double   InpTP_Single = 0.4;    // one-order mode (min lot too big for a split)
input double   InpSingleRatio = 1.5;  // single mode when min-lot notional > this x InpNotional
input double   InpSkipRatio   = 3.5;  // skip the index when min-lot notional > this x InpNotional
input int      InpEntryWinMin = 15;   // research: holds with 5-15 min late entry, fades at 30-60
input group "Size and risk"
input double   InpNotional  = 500;    // USD per order (two orders per signal = the paper's ~$1,000)
input double   InpKillUSD   = 700;    // paper plan kill -700
input datetime InpStartDate = D'2026.12.04 00:00';
input int      InpServerGMTOffset = 0;
input long     InpMagicBase = 81000;

#define NI 8
string NAMES[NI] = {"US500", "USTEC", "GER40", "UK100", "JP225", "FR40", "AUS200", "HK50"};
int    TZC[NI]   = {1, 1, 3, 2, 4, 3, 6, 5};          // 1 NY, 2 London, 3 Frankfurt/Paris, 4 Tokyo, 5 Hong Kong, 6 Sydney
int    OPN[NI]   = {930, 930, 900, 800, 900, 900, 1000, 930};
int    CLS[NI]   = {1600, 1600, 1730, 1630, 1530, 1730, 1600, 1600};
string sym[NI];
CTrade trade;
string GV;
int srvOff = 0;

//=== helpers ===============================================================
void Log(string what)
  {
   Print("TA3D | ", what);
   int h = FileOpen("TA3D_log.csv", FILE_READ | FILE_WRITE | FILE_CSV | FILE_ANSI, ',');
   if(h == INVALID_HANDLE) return;
   FileSeek(h, 0, SEEK_END); FileWrite(h, TimeToString(TimeCurrent(), TIME_DATE | TIME_SECONDS), what); FileClose(h);
  }
double GVGet(string k, double d = 0) { return GlobalVariableCheck(GV + k) ? GlobalVariableGet(GV + k) : d; }
void   GVSet(string k, double v)     { GlobalVariableSet(GV + k, v); }
string Resolve(string list)
  {
   if(list == "") return "";
   string c[]; int n = StringSplit(list, '|', c);
   string suf[] = {"m", "", "c", "Cash", ".cash"};
   for(int i = 0; i < n; i++)
      for(int j = 0; j < ArraySize(suf); j++)
        {
         string s = c[i] + suf[j];
         if(SymbolSelect(s, true) && SymbolInfoDouble(s, SYMBOL_POINT) > 0) return s;
        }
   return "";
  }
void SetFilling(string s)
  {
   long fl = SymbolInfoInteger(s, SYMBOL_FILLING_MODE);
   if((fl & SYMBOL_FILLING_FOK) != 0) trade.SetTypeFilling(ORDER_FILLING_FOK);
   else if((fl & SYMBOL_FILLING_IOC) != 0) trade.SetTypeFilling(ORDER_FILLING_IOC);
   else trade.SetTypeFilling(ORDER_FILLING_RETURN);
  }

//=== time ==================================================================
datetime NowServer() { datetime t = TimeTradeServer(); return t > 0 ? t : TimeCurrent(); }
datetime Day(datetime t) { return t - t % 86400; }
int HHMM(datetime t) { MqlDateTime m; TimeToStruct(t, m); return m.hour * 100 + m.min; }
int Mins(int hhmm) { return (hhmm / 100) * 60 + hhmm % 100; }
datetime MakeDate(int y, int mo, int d) { MqlDateTime m; m.year = y; m.mon = mo; m.day = d; m.hour = 0; m.min = 0; m.sec = 0; return StructToTime(m); }
datetime NthSunday(int year, int mon, int nth)
  { datetime t = MakeDate(year, mon, 1); MqlDateTime m; TimeToStruct(t, m); return t + ((7 - m.day_of_week) % 7 + 7 * (nth - 1)) * 86400; }
datetime LastSunday(int year, int mon)
  { datetime e = (mon == 12 ? MakeDate(year + 1, 1, 1) : MakeDate(year, mon + 1, 1)) - 86400; MqlDateTime m; TimeToStruct(e, m); return e - m.day_of_week * 86400; }
bool EUSummer(datetime u) { MqlDateTime m; TimeToStruct(u, m); return u >= LastSunday(m.year, 3) + 3600 && u < LastSunday(m.year, 10) + 3600; }
bool USSummer(datetime u) { MqlDateTime m; TimeToStruct(u, m); return u >= NthSunday(m.year, 3, 2) + 7 * 3600 && u < NthSunday(m.year, 11, 1) + 6 * 3600; }
// Sydney: AEDT from 1st Sunday of October 02:00 AEST (= Saturday 16:00 UTC) to 1st Sunday of April 03:00 AEDT (= Saturday 16:00 UTC)
bool AUSummer(datetime u) { MqlDateTime m; TimeToStruct(u, m); return u >= NthSunday(m.year, 10, 1) - 8 * 3600 || u < NthSunday(m.year, 4, 1) - 8 * 3600; }
int TZOffset(int tz, datetime u)
  {
   switch(tz)
     {
      case 1: return USSummer(u) ? -4 : -5;
      case 2: return EUSummer(u) ? 1 : 0;
      case 3: return EUSummer(u) ? 2 : 1;
      case 4: return 9;
      case 5: return 8;
      case 6: return AUSummer(u) ? 11 : 10;
     }
   return 0;
  }
datetime ToLocal(int tz, datetime server) { datetime u = server - srvOff * 3600; return u + TZOffset(tz, u) * 3600; }

//=== daily cash-session bars per index ======================================
datetime built[NI];
struct Sess { datetime d[]; double h[]; double l[]; double c[]; int n; };
Sess S[NI];
void Push(int k, datetime d, double h, double l, double c)
  {
   int j = S[k].n; ArrayResize(S[k].d, j + 1); ArrayResize(S[k].h, j + 1); ArrayResize(S[k].l, j + 1); ArrayResize(S[k].c, j + 1);
   S[k].d[j] = d; S[k].h[j] = h; S[k].l[j] = l; S[k].c[j] = c; S[k].n++;
  }
bool Build(int k)
  {
   datetime now = NowServer();
   MqlRates r[]; ArraySetAsSeries(r, false);
   int n = CopyRates(sym[k], PERIOD_M30, now - 340 * 86400, now, r);
   if(n <= 0) { Log(sym[k] + ": no M30 history yet (" + IntegerToString(GetLastError()) + ")"); return false; }
   int o = Mins(OPN[k]), cl = Mins(CLS[k]), need = (int)MathCeil(0.6 * (cl - o) / 30.0);
   datetime locNow = ToLocal(TZC[k], now); bool todayDone = Mins(HHMM(locNow)) >= cl;
   S[k].n = 0; ArrayResize(S[k].d, 0); ArrayResize(S[k].h, 0); ArrayResize(S[k].l, 0); ArrayResize(S[k].c, 0);
   datetime cd = 0; double ch = 0, cw = 0, cc = 0; int cnt = 0;
   for(int i = 0; i < n; i++)
     {
      if(r[i].time + 1800 > now) continue;                 // bar not closed yet
      datetime loc = ToLocal(TZC[k], r[i].time); int mm = Mins(HHMM(loc)); datetime d = Day(loc);
      if(mm < o || mm >= cl) continue;                     // outside the cash session
      if(d != cd)
        {
         if(cd != 0 && cnt >= need) Push(k, cd, ch, cw, cc);
         cd = d; ch = r[i].high; cw = r[i].low; cnt = 0;
        }
      ch = MathMax(ch, r[i].high); cw = MathMin(cw, r[i].low); cc = r[i].close; cnt++;
     }
   if(cd != 0 && cnt >= need && !(cd == Day(locNow) && !todayDone)) Push(k, cd, ch, cw, cc);
   built[k] = now;
   return S[k].n > 0;
  }
// signal + ATR on the last session (index j)
bool Signal(int k, int j, double &atr, string &why)
  {
   atr = 0; why = "";
   if(j < InpSMA || j < InpATRDays + 1 || j < InpDownDays) { why = StringFormat("only %d sessions of history (need %d)", j + 1, InpSMA + 1); return false; }
   double sma = 0; for(int q = j - InpSMA + 1; q <= j; q++) sma += S[k].c[q]; sma /= InpSMA;
   for(int q = j - InpATRDays + 1; q <= j; q++)
      atr += MathMax(S[k].h[q] - S[k].l[q], MathMax(MathAbs(S[k].h[q] - S[k].c[q - 1]), MathAbs(S[k].l[q] - S[k].c[q - 1])));
   atr /= InpATRDays;
   bool dn = true; for(int q = 0; q < InpDownDays; q++) if(!(S[k].c[j - q] < S[k].c[j - q - 1])) dn = false;
   bool up = S[k].c[j] > sma;
   why = StringFormat("close %.2f prev %.2f %.2f %.2f, SMA200 %.2f, ATR %.2f", S[k].c[j], S[k].c[j - 1], S[k].c[j - 2], S[k].c[j - 3], sma, atr);
   return dn && up;
  }

//=== orders ================================================================
long Magic(int k, int sub) { return InpMagicBase + k * 10 + sub; }
bool HasPos(long magic)
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
      if(PositionGetTicket(i) != 0 && PositionGetInteger(POSITION_MAGIC) == magic) return true;
   return false;
  }
bool ClosedSince(long magic, datetime fromServer)
  {
   if(!HistorySelect(fromServer, NowServer() + 60)) return false;
   for(int i = HistoryDealsTotal() - 1; i >= 0; i--)
     {
      ulong d = HistoryDealGetTicket(i);
      if(HistoryDealGetInteger(d, DEAL_MAGIC) == magic && HistoryDealGetInteger(d, DEAL_ENTRY) != DEAL_ENTRY_IN) return true;
     }
   return false;
  }
double LotFor(int k)
  {
   string s = sym[k];
   double px = SymbolInfoDouble(s, SYMBOL_ASK), tv = SymbolInfoDouble(s, SYMBOL_TRADE_TICK_VALUE), ts = SymbolInfoDouble(s, SYMBOL_TRADE_TICK_SIZE);
   double step = SymbolInfoDouble(s, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(s, SYMBOL_VOLUME_MIN);
   if(px <= 0 || tv <= 0 || ts <= 0) return mn;
   double perLot = px * tv / ts;                       // USD notional of 1 lot
   double lot = MathFloor(InpNotional / perLot / step + 0.5) * step;
   return NormalizeDouble(MathMax(mn, lot), 2);
  }

double MinNotional(int k)
  {
   string s = sym[k];
   double px = SymbolInfoDouble(s, SYMBOL_ASK), tv = SymbolInfoDouble(s, SYMBOL_TRADE_TICK_VALUE), ts = SymbolInfoDouble(s, SYMBOL_TRADE_TICK_SIZE);
   if(px <= 0 || tv <= 0 || ts <= 0) return 0;
   return SymbolInfoDouble(s, SYMBOL_VOLUME_MIN) * px * tv / ts;
  }

//=== kill ==================================================================
bool OurMagic(long m) { return m >= InpMagicBase && m < InpMagicBase + NI * 10; }
void UpdateKill()
  {
   if(GVGet("KILL") > 0 || !HistorySelect(InpStartDate, NowServer() + 86400)) return;
   double eq = 0, peak = 0, fl = 0;
   for(int i = 0; i < HistoryDealsTotal(); i++)
     {
      ulong d = HistoryDealGetTicket(i);
      if(!OurMagic(HistoryDealGetInteger(d, DEAL_MAGIC))) continue;
      eq += HistoryDealGetDouble(d, DEAL_PROFIT) + HistoryDealGetDouble(d, DEAL_SWAP) + HistoryDealGetDouble(d, DEAL_COMMISSION);
      if(HistoryDealGetInteger(d, DEAL_ENTRY) != DEAL_ENTRY_IN) peak = MathMax(peak, eq);
     }
   for(int i = PositionsTotal() - 1; i >= 0; i--)
      if(PositionGetTicket(i) != 0 && OurMagic(PositionGetInteger(POSITION_MAGIC))) fl += PositionGetDouble(POSITION_PROFIT) + PositionGetDouble(POSITION_SWAP);
   if(peak - (eq + fl) >= InpKillUSD)
     {
      GVSet("KILL", 1);
      Log(StringFormat("KILL SWITCH: P&L %.2f vs peak %.2f. Closing all and stopping.", eq + fl, peak));
      for(int i = PositionsTotal() - 1; i >= 0; i--)
        {
         ulong tk = PositionGetTicket(i);
         if(tk != 0 && OurMagic(PositionGetInteger(POSITION_MAGIC))) { SetFilling(PositionGetString(POSITION_SYMBOL)); trade.PositionClose(tk); }
        }
     }
  }

//=== main ==================================================================
void StepIndex(int k)
  {
   if(sym[k] == "") return;
   datetime now = NowServer(), loc = ToLocal(TZC[k], now), today = Day(loc);
   int mm = Mins(HHMM(loc)), cl = Mins(CLS[k]);
   if(mm < cl || mm > cl + InpEntryWinMin) return;                  // only in the entry window after the cash close
   if(GVGet("DEC" + IntegerToString(k)) == (double)today) return;   // decided today already
   if(now - built[k] >= 30 || built[k] == 0) Build(k);
   int j = S[k].n - 1;
   if(j < 0 || S[k].d[j] != today) { if(mm >= cl + 5) { GVSet("DEC" + IntegerToString(k), (double)today); Log(sym[k] + ": no full cash session today"); } return; }
   double atr; string why;
   bool sig = Signal(k, j, atr, why);
   GVSet("DEC" + IntegerToString(k), (double)today);
   if(!sig) { Log(StringFormat("%s %s: no signal (%s)", sym[k], TimeToString(today, TIME_DATE), why)); return; }
   if(today < Day(InpStartDate) || GVGet("KILL") > 0) { Log(sym[k] + ": signal, but before start date / kill switch on"); return; }
   datetime dayStartServer = now - (mm * 60);                       // local midnight in server time
   double tps[2]; int subs[2]; tps[0] = InpTP_A; tps[1] = InpTP_B; subs[0] = 3; subs[1] = 8;
   int nOrd = 2;
   if(MinNotional(k) > InpSkipRatio * InpNotional) { Log(StringFormat("%s: signal skipped, min lot worth $%.0f > %.1f x $%.0f (too big for this account)", sym[k], MinNotional(k), InpSkipRatio, InpNotional)); return; }
   if(MinNotional(k) > InpSingleRatio * InpNotional) { nOrd = 1; tps[0] = InpTP_Single; subs[0] = 4; Log(StringFormat("%s: min lot worth $%.0f > %.1f x $%.0f, one order at TP %.1f ATR", sym[k], MinNotional(k), InpSingleRatio, InpNotional, InpTP_Single)); }
   SetFilling(sym[k]);
   for(int q = 0; q < nOrd; q++)
     {
      long mg = Magic(k, subs[q]);
      if(HasPos(mg)) { Log(StringFormat("%s TP%.1f: signal skipped, order still open", sym[k], tps[q])); continue; }
      if(ClosedSince(mg, dayStartServer)) { Log(StringFormat("%s TP%.1f: signal skipped, an order closed today (paper rule)", sym[k], tps[q])); continue; }
      double ask = SymbolInfoDouble(sym[k], SYMBOL_ASK); int dg = (int)SymbolInfoInteger(sym[k], SYMBOL_DIGITS);
      double lot = LotFor(k);
      trade.SetExpertMagicNumber(mg);
      double sl = NormalizeDouble(ask - InpStopATR * atr, dg), tp = NormalizeDouble(ask + tps[q] * atr, dg);
      if(trade.Buy(lot, sym[k], 0, sl, tp, StringFormat("TA3D TP%.1f", tps[q])))
        {
         double f = trade.ResultPrice() > 0 ? trade.ResultPrice() : ask;
         sl = NormalizeDouble(f - InpStopATR * atr, dg); tp = NormalizeDouble(f + tps[q] * atr, dg);
         for(int i = PositionsTotal() - 1; i >= 0; i--)
           {
            ulong tk = PositionGetTicket(i);
            if(tk != 0 && PositionGetInteger(POSITION_MAGIC) == mg) trade.PositionModify(tk, sl, tp);
           }
         Log(StringFormat("ENTRY %s TP%.1f: buy %.2f at %.2f, TP %.2f, stop %.2f (%s)", sym[k], tps[q], lot, f, tp, sl, why));
        }
      else
        {
         Log(StringFormat("%s entry failed %d, will retry in the window", sym[k], trade.ResultRetcode()));
         GVSet("DEC" + IntegerToString(k), 0);
        }
     }
  }
datetime lastKill = 0;
void Step()
  {
   if(NowServer() - lastKill >= 10) { lastKill = NowServer(); UpdateKill(); }
   for(int k = 0; k < NI; k++) StepIndex(k);
  }
int OnInit()
  {
   GV = "TA3D_" + IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN)) + "_";
   srvOff = InpServerGMTOffset;
   if(!MQLInfoInteger(MQL_TESTER))
     {
      int det = (int)MathRound((double)(TimeTradeServer() - TimeGMT()) / 3600.0);
      if(det != srvOff && MathAbs(det) <= 14) { Log(StringFormat("server GMT offset %d detected (input %d), using %d", det, srvOff, det)); srvOff = det; }
     }
   string lists[NI]; lists[0] = InpUS500; lists[1] = InpUSTEC; lists[2] = InpGER40; lists[3] = InpUK100; lists[4] = InpJP225; lists[5] = InpFR40; lists[6] = InpAUS200; lists[7] = InpHK50;
   string msg = "";
   for(int k = 0; k < NI; k++)
     {
      sym[k] = Resolve(lists[k]); built[k] = 0;
      if(sym[k] == "") { if(lists[k] != "") msg += " " + NAMES[k] + "=NOT FOUND"; continue; }
      Build(k);
      datetime loc = ToLocal(TZC[k], NowServer());
      msg += StringFormat(" %s=%s(%d sessions, lot %.2f, local %s)", NAMES[k], sym[k], S[k].n, LotFor(k), TimeToString(loc, TIME_MINUTES));
      if(S[k].n < InpSMA + 1) Log(StringFormat("WARNING %s: only %d sessions of M30 history; open a %s M30 chart and scroll back, or raise Max bars in chart", sym[k], S[k].n, sym[k]));
     }
   trade.SetDeviationInPoints(100);
   Log(StringFormat("start: server GMT%+d |%s | notional %.0f per order x2 | kill %.0f", srvOff, msg, InpNotional, InpKillUSD));
   EventSetTimer(5);
   return INIT_SUCCEEDED;
  }
void OnDeinit(const int reason) { EventKillTimer(); }
void OnTick()  { Step(); }
void OnTimer() { Step(); }
//+------------------------------------------------------------------+
