import pandas as pd, numpy as np, re
CITY = {"Atlanta":"ATL","Boston":"BOS","Brooklyn":"BRK","Charlotte":"CHO","Chicago":"CHI","Cleveland":"CLE","Dallas":"DAL","Denver":"DEN",
"Detroit":"DET","Golden State":"GSW","Houston":"HOU","Indiana":"IND","LA Clippers":"LAC","LA Lakers":"LAL","Memphis":"MEM","Miami":"MIA",
"Milwaukee":"MIL","Minnesota":"MIN","New Orleans":"NOP","New York":"NYK","Oklahoma City":"OKC","Orlando":"ORL","Philadelphia":"PHI",
"Phoenix":"PHO","Portland":"POR","Sacramento":"SAC","San Antonio":"SAS","Toronto":"TOR","Utah":"UTA","Washington":"WAS"}
F = {2025:'Past Seasons/2024-2025_NBA_Box_Score_Team-Stats.xlsx', 2026:'Past Seasons/2025-2026_NBA_Box_Score_Team-Stats.xlsx',
     2027:'Current Season/12-04-2026-nba-season-team-feed (1).xlsx'}
def val(x):
    s = str(x).strip().lower()
    if s in ('', 'nan', 'pk', 'pick'): return (0.0, 'sp') if s in ('pk', 'pick') else (None, None)
    m = re.match(r'^([+-]?\d+(?:\.\d+)?)\s*([ou])?', s)
    if not m: return (None, None)
    v = float(m.group(1)); return (v, 'tot' if m.group(2) else 'sp')
rows = []
for season, f in F.items():
    X = pd.read_excel('/home/claude/bdb/' + f); X.columns = [re.sub(r'\s+', ' ', str(c)).strip() for c in X.columns]
    X = X[~X['BIGDATABALL DATASET'].str.contains('Playoff|Play-In', na=False)]
    for gid, G in X.groupby('GAME-ID'):
        if len(G) != 2: continue
        h = G[G['VENUE (R/H/N)'] == 'H']; a = G[G['VENUE (R/H/N)'] == 'R']
        if len(h) != 1: h, a = G.iloc[[1]], G.iloc[[0]]
        h, a = h.iloc[0], a.iloc[0]
        r = dict(season=season, gid=gid, date=pd.to_datetime(h['DATE'], format='mixed').strftime('%Y%m%d'),
                 home=CITY.get(h['TEAM']), away=CITY.get(a['TEAM']), hs=h['F'], as_=a['F'],
                 sp_open=float(h['OPENING SPREAD']), sp_close=float(h['CLOSING SPREAD']),
                 tot_open=float(h['OPENING TOTAL']), tot_close=float(h['CLOSING TOTAL']),
                 h1_home=h['1Q'] + h['2Q'], h1_away=a['1Q'] + a['2Q'], rest_h=str(h['TEAM REST DAYS']), rest_a=str(a['TEAM REST DAYS']),
                 crew=str(h['CREW CHIEF']), ml_home=h['MONEYLINE'])
        for k in (1, 2, 3):
            sp = tot = None
            for row, sign in ((h, 1), (a, -1)):
                v, t = val(row[f'LINE MOVEMENT #{k}'])
                if t == 'sp': sp = v * sign
                elif t == 'tot': tot = v
            r[f'sp_m{k}'] = sp; r[f'tot_m{k}'] = tot
        # halftime line
        for row, sign in ((h, 1), (a, -1)):
            v, t = val(row['HALFTIME'])
            if t == 'sp': r['h1_sp'] = v * sign
            elif t == 'tot': r['h1_tot'] = v
        rows.append(r)
L = pd.DataFrame(rows); L['margin'] = L.hs - L.as_; L['total'] = L.hs + L.as_
L.to_csv('/home/claude/bdb/work/lines.csv', index=False)
print(L.groupby('season').size()); print(L.isna().mean().round(3).to_dict())
print(L.head(3).T)
