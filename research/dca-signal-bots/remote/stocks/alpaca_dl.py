# Pull Alpaca 1-min bars (adjustment=all, feed sip else iex) 2016-01 .. now into alp/{SYM}.csv.gz (stamps UTC).
import requests, pandas as pd, sys, os, time
H = {'APCA-API-KEY-ID': 'x', 'APCA-API-SECRET-KEY': 'y'}  # proxy replaces these
U = 'https://data.alpaca.markets/v2/stocks/{s}/bars'
def get(sym, feed):
    rows = []; tok = None
    while True:
        q = dict(timeframe='1Min', start='2016-01-01T00:00:00Z', end=pd.Timestamp.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'),
                 adjustment='all', feed=feed, limit=10000, sort='asc')
        if tok: q['page_token'] = tok
        for k in range(6):
            r = requests.get(U.format(s=sym), params=q, headers=H, timeout=60)
            if r.status_code == 429: time.sleep(5 * (k + 1)); continue
            break
        r.raise_for_status(); j = r.json(); rows += j.get('bars') or []
        tok = j.get('next_page_token')
        if not tok: break
    return pd.DataFrame(rows)
if __name__ == '__main__':
    os.makedirs('alp', exist_ok=True)
    for s in sys.argv[1:]:
        for feed in ('sip', 'iex'):
            try: d = get(s, feed); break
            except requests.HTTPError as e: print(s, feed, 'failed', e, flush=True); d = None
        if d is None or d.empty: print(s, 'NO DATA', flush=True); continue
        d[['t', 'o', 'h', 'l', 'c', 'v']].to_csv(f'alp/{s}.csv.gz', index=False)
        print(s, feed, len(d), d.t.iloc[0], d.t.iloc[-1], flush=True)
