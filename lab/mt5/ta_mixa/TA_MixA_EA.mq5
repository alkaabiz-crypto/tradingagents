//+------------------------------------------------------------------+
//| TA_MixA_EA.mq5 - tradingagents "MIX A" $1k portfolio, 7 bots     |
//| SHADOW / DEMO ONLY. Separate from the day-trader-skill EAs.      |
//|                                                                  |
//| Rules copied from tradingagents-lab/robust_dip_paper/            |
//| robust_dip_paper.py bot() and mixA_paper.py (Dec 4 2026,          |
//| research/portfolio_dec4/README.md):                               |
//|                                                                  |
//|  slot 0  US500  %R10 dip : close above its 200-day average AND    |
//|          close in the bottom 20% of the 10-day high-low range     |
//|          (%R10 < -80) -> buy. TP +0.8 ATR14, stop -3 ATR14, or    |
//|          sell at the cash close of the first day that closes      |
//|          above the prior day's high.                              |
//|  slot 1  US500  3-down quick: 3 down closes in a row AND close    |
//|          above the 200-day average -> buy. TP +0.3, stop -3 ATR.  |
//|  slot 2  USTEC  3-down : same signal, TP +0.8, stop -3 ATR.       |
//|  slot 3  UK100  3-down : TP +0.8, stop -3 ATR.                    |
//|  slot 4  JP225  3-down : TP +0.8, stop -3 ATR.                    |
//|  slot 5  FR40   3-down : TP +0.8, stop -3 ATR.                    |
//|  slot 6  US500  Turn of Month: local date >= 25th AND 2 down      |
//|          closes in a row -> buy. Sell at the cash close of the    |
//|          first day with RSI(2) > 65 (Wilder, alpha 0.5).          |
//|          No stop, no target (as the paper rule; kill switch      |
//|          covers it). Optional emergency stop InpTomStopATR.       |
//|                                                                  |
//|  Daily bar  each index's cash session in its own local time,     |
//|             built from the CFD's M30 bars (days with fewer than  |
//|             60% of the bars are skipped):                        |
//|               US500/USTEC 09:30-16:00 New York                   |
//|               UK100       08:00-16:30 London                     |
//|               JP225       09:00-15:30 Tokyo                      |
//|               FR40        09:00-17:30 Paris                      |
//|  Decisions  once per index per day, in the first InpEntryWinMin  |
//|             minutes after its cash close: first the close-based  |
//|             exits (slots 0 and 6, only for orders opened before  |
//|             today), then new entries.                            |
//|  Entry      one order per slot at the minimum lot (Exness:       |
//|             US500 0.14, USTEC 0.05, UK100 0.05, JP225 3.0, FR40  |
//|             0.05). ATR14 of the cash-session bars, fixed at      |
//|             entry; TP/stop held at the broker (24 h).            |
//|  Per slot   no new entry while that slot's order is open, and    |
//|             none on a day it closed (as the paper code).         |
//|  Safety     a slot is skipped if its min lot is worth more than  |
//|             InpMaxNotional USD.                                  |
//|  Kill       all 7 slots: P&L (closed + open) since InpStartDate  |
//|             <= -InpKillUSD (default $400, as mixA_paper.py)       |
//|             -> close all, no new orders. InpKillFromPeak = true  |
//|             measures from the closed-trade peak instead.         |
//| Magic numbers 83000 + slot (83000..83006). Does not touch the    |
//| TA_Down3Q_EA (81xxx), TA_WVF_EA (82000), Set C, DTS, Plan A.               |
//| Backtest (bots' own code 1990-2026, daily, real min lots):       |
//|   $225 / $183 / $331 per yr (1990-2011 / 2012-23 / 2024+),       |
//|   worst drop $277 (1990-2011) / $316 (unseen 2012-26), 86% wins. |
//| Not financial advice.                                            |
//+------------------------------------------------------------------+
#property copyright "tradingagents lab"
#property version   "1.00"
#include <Trade/Trade.mqh>

input group "Markets (blank = off). Several names may be given, separated by |"
input string   InpUS500  = "US500|SPX500|US500Cash";
input string   InpUSTEC  = "USTEC|NAS100|US100";
input string   InpUK100  = "UK100|FTSE100";
input string   InpJP225  = "JP225|JPN225|NIKKEI225";
input string   InpFR40   = "FR40|FRA40|CAC40";
input group "Slots on/off"
input bool     InpSlot0_US500_WR10  = true;
input bool     InpSlot1_US500_D3Q   = true;
input bool     InpSlot2_USTEC_D3    = true;
input bool     InpSlot3_UK100_D3    = true;
input bool     InpSlot4_JP225_D3    = true;
input bool     InpSlot5_FR40_D3     = true;
input bool     InpSlot6_US500_TOM   = true;
input group "Rules (frozen)"
input int      InpSMA       = 200;
input int      InpATRDays   = 14;
input double   InpStopATR   = 3.0;
input double   InpTomStopATR = 0;     // 0 = no stop on Turn of Month (paper rule); e.g. 6 = emergency stop
input int      InpEntryWinMin = 15;
input group "Size and risk"
input double   InpLotsOverride = 0;   // 0 = broker minimum lot on every slot (the tested size)
input double   InpMaxNotional = 2500; // skip a slot whose min lot is worth more than this (USD)
input double   InpKillUSD   = 400;
input bool     InpKillFromPeak = false;
input datetime InpStartDate = D'2026.12.04 00:00';
input int      InpServerGMTOffset = 0;
input long     InpMagicBase = 83000;

#define NI 5
#define NS 7
#define R_WR10 1
#define R_D3   2
#define R_TOM  3
string NAMES[NI] = {"US500", "USTEC", "UK100", "JP225", "FR40"};
int    TZC[NI]   = {1, 1, 2, 4, 3};          // 1 NY, 2 London, 3 Paris, 4 Tokyo
int    OPN[NI]   = {930, 930, 800, 900, 900};
int    CLS[NI]   = {1600, 1600, 1630, 1530, 1730};
int    SIX[NS]   = {0, 0, 1, 2, 3, 4, 0};    // slot -> index
int    SRULE[NS] = {R_WR10, R_D3, R_D3, R_D3, R_D3, R_D3, R_TOM};
double STP[NS]   = {0.8, 0.3, 0.8, 0.8, 0.8, 0.8, 0};
string SNAME[NS] = {"US500 %R10", "US500 3-down quick", "USTEC 3-down", "UK100 3-down", "JP225 3-down", "FR40 3-down", "US500 TOM"};
bool   SON[NS];
string sym[NI];
CTrade trade;
string GV;
int srvOff = 0;

//=== helpers ===============================================================
void Log(string what)
  {
   Print("TAMIXA | ", what);
   int h = FileOpen("TA_MixA_log.csv", FILE_READ | FILE_WRITE | FILE_CSV | FILE_ANSI, ',');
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

//=== time (same clock as TA_Down3Q_EA, checked vs tz database 2024-30) ======
datetime NowServer() { datetime t = TimeTradeServer(); return t > 0 ? t : TimeCurrent(); }
datetime Day(datetime t) { return t - t % 86400; }
int HHMM(datetime t) { MqlDateTime m; TimeToStruct(t, m); return m.hour * 100 + m.min; }
int DOM(datetime t) { MqlDateTime m; TimeToStruct(t, m); return m.day; }
int Mins(int hhmm) { return (hhmm / 100) * 60 + hhmm % 100; }
datetime MakeDate(int y, int mo, int d) { MqlDateTime m; m.year = y; m.mon = mo; m.day = d; m.hour = 0; m.min = 0; m.sec = 0; return StructToTime(m); }
datetime NthSunday(int year, int mon, int nth)
  { datetime t = MakeDate(year, mon, 1); MqlDateTime m; TimeToStruct(t, m); return t + ((7 - m.day_of_week) % 7 + 7 * (nth - 1)) * 86400; }
datetime LastSunday(int year, int mon)
  { datetime e = (mon == 12 ? MakeDate(year + 1, 1, 1) : MakeDate(year, mon + 1, 1)) - 86400; MqlDateTime m; TimeToStruct(e, m); return e - m.day_of_week * 86400; }
bool EUSummer(datetime u) { MqlDateTime m; TimeToStruct(u, m); return u >= LastSunday(m.year, 3) + 3600 && u < LastSunday(m.year, 10) + 3600; }
bool USSummer(datetime u) { MqlDateTime m; TimeToStruct(u, m); return u >= NthSunday(m.year, 3, 2) + 7 * 3600 && u < NthSunday(m.year, 11, 1) + 6 * 3600; }
int TZOffset(int tz, datetime u)
  {
   switch(tz)
     {
      case 1: return USSummer(u) ? -4 : -5;
      case 2: return EUSummer(u) ? 1 : 0;
      case 3: return EUSummer(u) ? 2 : 1;
      case 4: return 9;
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

//=== indicators on session j ================================================
double ATR(int k, int j)
  {
   double a = 0;
   for(int q = j - InpATRDays + 1; q <= j; q++)
      a += MathMax(S[k].h[q] - S[k].l[q], MathMax(MathAbs(S[k].h[q] - S[k].c[q - 1]), MathAbs(S[k].l[q] - S[k].c[q - 1])));
   return a / InpATRDays;
  }
double SMA(int k, int j) { double s = 0; for(int q = j - InpSMA + 1; q <= j; q++) s += S[k].c[q]; return s / InpSMA; }
bool Down(int k, int j, int days) { for(int q = 0; q < days; q++) if(!(S[k].c[j - q] < S[k].c[j - q - 1])) return false; return true; }
double WR10(int k, int j)
  {
   double hh = S[k].h[j], ll = S[k].l[j];
   for(int q = j - 9; q <= j; q++) { hh = MathMax(hh, S[k].h[q]); ll = MathMin(ll, S[k].l[q]); }
   if(hh - ll <= 0) return 0;
   return (hh - S[k].c[j]) / (hh - ll) * -100.0;
  }
// RSI(2) as pandas ewm(alpha=0.5, adjust=False) from the first change
double RSI2(int k, int j)
  {
   double ag = 0, al = 0;
   for(int q = 1; q <= j; q++)
     {
      double ch = S[k].c[q] - S[k].c[q - 1], g = MathMax(ch, 0), l = MathMax(-ch, 0);
      if(q == 1) { ag = g; al = l; } else { ag = 0.5 * g + 0.5 * ag; al = 0.5 * l + 0.5 * al; }
     }
   if(al == 0) return ag > 0 ? 100 : -1;   // -1 = undefined (no move) -> never > 65
   return 100 - 100 / (1 + ag / al);
  }
bool Signal(int s, int j, double &atr, string &why)
  {
   int k = SIX[s]; atr = 0; why = "";
   if(j < InpSMA || j < InpATRDays + 1 || j < 10) { why = StringFormat("only %d sessions of history (need %d)", j + 1, InpSMA + 1); return false; }
   atr = ATR(k, j);
   if(SRULE[s] == R_TOM)
     {
      bool sg = DOM(S[k].d[j]) >= 25 && Down(k, j, 2);
      why = StringFormat("day %d, close %.2f prev %.2f %.2f", DOM(S[k].d[j]), S[k].c[j], S[k].c[j - 1], S[k].c[j - 2]);
      return sg;
     }
   double sma = SMA(k, j); bool up = S[k].c[j] > sma;
   if(SRULE[s] == R_WR10)
     {
      double w = WR10(k, j);
      why = StringFormat("%%R10 %.1f, close %.2f, SMA200 %.2f, ATR %.2f", w, S[k].c[j], sma, atr);
      return up && w < -80;
     }
   why = StringFormat("close %.2f prev %.2f %.2f %.2f, SMA200 %.2f, ATR %.2f", S[k].c[j], S[k].c[j - 1], S[k].c[j - 2], S[k].c[j - 3], sma, atr);
   return up && Down(k, j, 3);
  }

//=== orders ================================================================
long Magic(int s) { return InpMagicBase + s; }
bool OurMagic(long m) { return m >= InpMagicBase && m < InpMagicBase + NS; }
ulong PosTicket(long magic, datetime &opened)
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong tk = PositionGetTicket(i);
      if(tk != 0 && PositionGetInteger(POSITION_MAGIC) == magic) { opened = (datetime)PositionGetInteger(POSITION_TIME); return tk; }
     }
   return 0;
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
double MinNotional(int k)
  {
   string s = sym[k];
   double px = SymbolInfoDouble(s, SYMBOL_ASK), tv = SymbolInfoDouble(s, SYMBOL_TRADE_TICK_VALUE), ts = SymbolInfoDouble(s, SYMBOL_TRADE_TICK_SIZE);
   if(px <= 0 || tv <= 0 || ts <= 0) return 0;
   return SymbolInfoDouble(s, SYMBOL_VOLUME_MIN) * px * tv / ts;
  }
double LotFor(int k)
  {
   double mn = SymbolInfoDouble(sym[k], SYMBOL_VOLUME_MIN), step = SymbolInfoDouble(sym[k], SYMBOL_VOLUME_STEP);
   if(InpLotsOverride <= 0) return mn;
   return NormalizeDouble(MathMax(mn, MathFloor(InpLotsOverride / step + 0.5) * step), 2);
  }

//=== kill ==================================================================
bool Killed() { return GVGet("KILL") > 0; }
void UpdateKill()
  {
   if(Killed() || !HistorySelect(InpStartDate, NowServer() + 86400)) return;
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
   double ref = InpKillFromPeak ? peak : 0;
   if(ref - (eq + fl) >= InpKillUSD)
     {
      GVSet("KILL", 1);
      Log(StringFormat("KILL SWITCH: P&L %.2f (ref %.2f, limit %.0f). Closing all MIX A orders and stopping.", eq + fl, ref, InpKillUSD));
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
   if(mm < cl || mm > cl + InpEntryWinMin) return;                  // only in the window after the cash close
   if(GVGet("DEC" + IntegerToString(k)) == (double)today) return;   // decided today already
   if(now - built[k] >= 30 || built[k] == 0) Build(k);
   int j = S[k].n - 1;
   if(j < 0 || S[k].d[j] != today) { if(mm >= cl + 5) { GVSet("DEC" + IntegerToString(k), (double)today); Log(sym[k] + ": no full cash session today"); } return; }
   datetime dayStartServer = now - (mm * 60) - (now % 60);           // local midnight in server time
   bool retry = false;
   SetFilling(sym[k]);
   // 1) close-based exits (paper: checked after stop/target, only from the day after entry)
   for(int s = 0; s < NS; s++)
     {
      if(SIX[s] != k || !SON[s] || (SRULE[s] != R_WR10 && SRULE[s] != R_TOM)) continue;
      datetime op; ulong tk = PosTicket(Magic(s), op);
      if(tk == 0 || op >= dayStartServer || j < 1) continue;
      bool ex = false; string why = "";
      if(SRULE[s] == R_WR10 && S[k].c[j] > S[k].h[j - 1]) { ex = true; why = StringFormat("close %.2f above prior high %.2f", S[k].c[j], S[k].h[j - 1]); }
      if(SRULE[s] == R_TOM) { double r = RSI2(k, j); if(r > 65) { ex = true; why = StringFormat("RSI2 %.1f > 65", r); } }
      if(!ex) continue;
      if(trade.PositionClose(tk)) Log(StringFormat("EXIT %s: %s", SNAME[s], why));
      else { Log(StringFormat("EXIT %s failed %d, will retry", SNAME[s], trade.ResultRetcode())); retry = true; }
     }
   // 2) entries
   if(today < Day(InpStartDate) || Killed())
     { GVSet("DEC" + IntegerToString(k), retry ? 0.0 : (double)today); return; }
   for(int s = 0; s < NS; s++)
     {
      if(SIX[s] != k || !SON[s]) continue;
      double atr; string why;
      bool sig = Signal(s, j, atr, why);
      if(!sig) { Log(StringFormat("%s %s: no signal (%s)", SNAME[s], TimeToString(today, TIME_DATE), why)); continue; }
      long mg = Magic(s); datetime op;
      if(PosTicket(mg, op) != 0) { Log(SNAME[s] + ": signal skipped, order still open"); continue; }
      if(ClosedSince(mg, dayStartServer)) { Log(SNAME[s] + ": signal skipped, an order closed today (paper rule)"); continue; }
      if(MinNotional(k) > InpMaxNotional) { Log(StringFormat("%s: signal skipped, min lot worth $%.0f > $%.0f", SNAME[s], MinNotional(k), InpMaxNotional)); continue; }
      double ask = SymbolInfoDouble(sym[k], SYMBOL_ASK); int dg = (int)SymbolInfoInteger(sym[k], SYMBOL_DIGITS);
      double lot = LotFor(k);
      double stopATR = SRULE[s] == R_TOM ? InpTomStopATR : InpStopATR;
      trade.SetExpertMagicNumber(mg);
      double sl = stopATR > 0 ? NormalizeDouble(ask - stopATR * atr, dg) : 0, tp = STP[s] > 0 ? NormalizeDouble(ask + STP[s] * atr, dg) : 0;
      if(trade.Buy(lot, sym[k], 0, sl, tp, "TAMIXA " + IntegerToString(s)))
        {
         double f = trade.ResultPrice() > 0 ? trade.ResultPrice() : ask;
         sl = stopATR > 0 ? NormalizeDouble(f - stopATR * atr, dg) : 0; tp = STP[s] > 0 ? NormalizeDouble(f + STP[s] * atr, dg) : 0;
         if(sl > 0 || tp > 0)
            for(int i = PositionsTotal() - 1; i >= 0; i--)
              {
               ulong tk = PositionGetTicket(i);
               if(tk != 0 && PositionGetInteger(POSITION_MAGIC) == mg) trade.PositionModify(tk, sl, tp);
              }
         Log(StringFormat("ENTRY %s: buy %.2f %s at %.2f, TP %.2f, stop %.2f (%s)", SNAME[s], lot, sym[k], f, tp, sl, why));
        }
      else { Log(StringFormat("%s entry failed %d, will retry in the window", SNAME[s], trade.ResultRetcode())); retry = true; }
     }
   GVSet("DEC" + IntegerToString(k), retry ? 0.0 : (double)today);
  }
datetime lastKill = 0;
void Step()
  {
   if(NowServer() - lastKill >= 10) { lastKill = NowServer(); UpdateKill(); }
   for(int k = 0; k < NI; k++) StepIndex(k);
  }
int OnInit()
  {
   GV = "TAMIXA_" + IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN)) + "_";
   srvOff = InpServerGMTOffset;
   if(!MQLInfoInteger(MQL_TESTER))
     {
      int det = (int)MathRound((double)(TimeTradeServer() - TimeGMT()) / 3600.0);
      if(det != srvOff && MathAbs(det) <= 14) { Log(StringFormat("server GMT offset %d detected (input %d), using %d", det, srvOff, det)); srvOff = det; }
     }
   SON[0] = InpSlot0_US500_WR10; SON[1] = InpSlot1_US500_D3Q; SON[2] = InpSlot2_USTEC_D3; SON[3] = InpSlot3_UK100_D3;
   SON[4] = InpSlot4_JP225_D3; SON[5] = InpSlot5_FR40_D3; SON[6] = InpSlot6_US500_TOM;
   string lists[NI]; lists[0] = InpUS500; lists[1] = InpUSTEC; lists[2] = InpUK100; lists[3] = InpJP225; lists[4] = InpFR40;
   string msg = "";
   for(int k = 0; k < NI; k++)
     {
      sym[k] = Resolve(lists[k]); built[k] = 0;
      if(sym[k] == "") { if(lists[k] != "") msg += " " + NAMES[k] + "=NOT FOUND"; continue; }
      Build(k);
      datetime loc = ToLocal(TZC[k], NowServer());
      msg += StringFormat(" %s=%s(%d sessions, lot %.2f ~$%.0f, local %s)", NAMES[k], sym[k], S[k].n, LotFor(k), MinNotional(k), TimeToString(loc, TIME_MINUTES));
      if(S[k].n < InpSMA + 1) Log(StringFormat("WARNING %s: only %d sessions of M30 history; open a %s M30 chart and scroll back, or raise Max bars in chart", sym[k], S[k].n, sym[k]));
     }
   trade.SetDeviationInPoints(100);
   Log(StringFormat("start v1.00: server GMT%+d |%s | min lots | kill %.0f %s", srvOff, msg, InpKillUSD, InpKillFromPeak ? "from peak" : "from start"));
   EventSetTimer(5);
   return INIT_SUCCEEDED;
  }
void OnDeinit(const int reason) { EventKillTimer(); }
void OnTick()  { Step(); }
void OnTimer() { Step(); }
//+------------------------------------------------------------------+
