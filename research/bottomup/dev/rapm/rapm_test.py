import pandas as pd, numpy as np, sys, scipy.sparse as sp
from sklearn.linear_model import Ridge
sys.path.insert(0, '/home/claude/bu/code'); import markets
FIX = {"BKN": "BRK", "CHA": "CHO", "PHX": "PHO", "GS": "GSW", "NO": "NOP", "NY": "NYK", "SA": "SAS", "UTAH": "UTA", "WSH": "WAS"}
LAM = float(sys.argv[1]) if len(sys.argv) > 1 else 3000; PRIOR_W = 0.5
S = pd.concat([pd.read_csv(f'/home/claude/bdb/work/segs_{t}.csv.gz').assign(season=t) for t in (2025, 2026)])
S['d8'] = pd.to_datetime(S.date, format='mixed').dt.strftime('%Y%m%d')
for c in ('away_team', 'home_team'): S[c] = S[c].replace(FIX)
S['poss'] = (S.a_poss + S.h_poss) / 2
S = S[S.poss > 0].copy()
S['y'] = (S.h_pts - S.a_pts) / S.poss * 100
af = S.a_five.str.split('|'); hf = S.h_five.str.split('|')
players = sorted({p for L in pd.concat([af, hf]) for p in L if p})
ix = {p: i for i, p in enumerate(players)}
rows, cols, vals = [], [], []
for r, (A, H) in enumerate(zip(af, hf)):
    for p in H:
        if p: rows.append(r); cols.append(ix[p]); vals.append(1.0)
    for p in A:
        if p: rows.append(r); cols.append(ix[p]); vals.append(-1.0)
X = sp.csr_matrix((vals, (rows, cols)), shape=(len(S), len(players)))
# per-game seconds per player (for expected minutes)
pg = []
for side, F, tc in (('a', af, 'away_team'), ('h', hf, 'home_team')):
    t = pd.DataFrame({'game_id': S.game_id.values, 'd8': S.d8.values, 'team': S[tc].values, 'dt': S.dt.values, 'f': F.values}).explode('f')
    pg.append(t[t.f != ''])
PG = pd.concat(pg).groupby(['game_id', 'd8', 'team', 'f'], as_index=False).dt.sum()
PG['min'] = PG.dt / 60
games = S[S.season == 2026].drop_duplicates('game_id')[['game_id', 'd8', 'away_team', 'home_team']]
games['h_pts'] = S[S.season == 2026].groupby('game_id').h_pts.sum().reindex(games.game_id).values
games['a_pts'] = S[S.season == 2026].groupby('game_id').a_pts.sum().reindex(games.game_id).values
ML = markets.market_lines('/home/claude/val/oapih')
dates = sorted(games.d8.unique()); dates = [d for d in dates if d >= '20251105']
out = []; coef = None; last_fit = None
for d in dates:
    if last_fit is None or (pd.Timestamp(d) - pd.Timestamp(last_fit)).days >= 7:
        m = (S.d8 < d).values
        w = S.poss.values * np.where(S.season.values == 2025, PRIOR_W, 1.0)
        R = Ridge(alpha=LAM, fit_intercept=True).fit(X[m], S.y.values[m], sample_weight=w[m])
        coef = pd.Series(R.coef_, index=players); hca = R.intercept_; last_fit = d
    hist = PG[PG.d8 < d]
    for g in games[games.d8 == d].itertuples():
        tonight = PG[PG.game_id == g.game_id]
        rat = {}
        for tm in (g.home_team, g.away_team):
            pl = tonight[tonight.team == tm].f.tolist()
            h = hist[hist.team == tm]
            lastg = h[h.d8 == h.d8.max()].f.tolist() if len(h) else pl
            def team_rating(roster):
                mins = {}
                for p in roster:
                    hp = PG[(PG.f == p) & (PG.d8 < d)].sort_values('d8').tail(10)
                    mins[p] = hp['min'].mean() if len(hp) else 12.0
                tot = sum(mins.values()) or 1
                return sum(coef.get(p, 0.0) * mins[p] / tot * 5 for p in roster)
            rat[tm] = (team_rating(pl), team_rating(lastg))
        mk = ML.get(d, {}).get((g.away_team, g.home_team))
        if not mk: continue
        out.append(dict(d8=d, game=f'{g.away_team}@{g.home_team}', margin=g.h_pts - g.a_pts, mkt=mk['margin_home'],
                        pred=(rat[g.home_team][0] - rat[g.away_team][0] + hca) * 0.99,
                        delta=((rat[g.home_team][0] - rat[g.home_team][1]) - (rat[g.away_team][0] - rat[g.away_team][1])) * 0.99))
O = pd.DataFrame(out); O.to_csv(f'/home/claude/bdb/work/rapm_out_{int(LAM)}.csv', index=False)
r = O.margin - O.mkt
print(f"lam {LAM}: n={len(O)} MAE market {np.abs(r).mean():.2f} rapm {np.abs(O.margin-O.pred).mean():.2f} | corr(pred-mkt, result-mkt) {np.corrcoef(O.pred-O.mkt, r)[0,1]:+.3f}"
      f" | corr(delta, result-mkt) {np.corrcoef(O.delta, r)[0,1]:+.3f} (games with |delta|>1.5: n={(O.delta.abs()>1.5).sum()}, corr {np.corrcoef(O.delta[O.delta.abs()>1.5], r[O.delta.abs()>1.5])[0,1]:+.3f})")
for k in (0.1, 0.2, 0.3):
    b = O.mkt + k * (O.pred - O.mkt); print(f"   blend {k}: MAE {np.abs(O.margin-b).mean():.3f}  RMSE {np.sqrt(((O.margin-b)**2).mean()):.3f} (mkt RMSE {np.sqrt((r**2).mean()):.3f})")
print(coef.sort_values().tail(8).round(1).to_dict())
