#!/usr/bin/env python3
"""
ClaudioPunt bottom-up: learned minutes model (5 Dec 2026, Andrew: "build a bottom up model" -> start with minutes).

Gradient-boosted trees (sklearn HistGradientBoosting, absolute-error loss) trained walk-forward on the box scores the model
already loads (cache/boxes.pkl). Predicts a player's minutes GIVEN THAT HE PLAYS, from:
  - his own recent minutes (three recency weights, last game, last 3, spread), games played, last season's average
  - his recent starter share, and tonight's role when the lineup is known (RotoWire slot / confirmed lineup)
  - days since his last game (returning from a layoff), team-game number in the season
  - minutes missing tonight: usual minutes of rotation team-mates who are out, in total and at his position (G / F / C)
  - the available rotation's usual minutes added up, his rank in it, and his minutes scaled so the team fills 240
  - expected margin from a walk-forward team-strength rating (blowout risk), rest days for both teams

Two fitted versions: "lineup" (tonight's starter flag known) and "no lineup". Fit once per box-score date, cached.

Backtest, 10 Nov - 3 Dec 2026 (trained on everything before 10 Nov; perfect availability, as in bottomup.py backtest),
rotation players (15+ actual minutes, 2,769 player-games):
  old minutes (bottomup.py)  MAE 4.11  bias -0.96
  learned, no lineup          MAE 3.91  bias -1.01
  learned, lineup known       MAE 3.78  bias -0.92
All players who played (3,617, vs the live board's logged minutes): live 5.27 / -2.14, learned 4.21 (no lineup), 4.04
(lineup); RotoWire's projected minutes 5.58 / -1.81 on the 2,462 it covers, and blending RotoWire in made it worse
(50/50: 4.59) - so the learned minutes replace the RotoWire blend (RW_W -> MIN_RW_W).
"""
import os, pickle
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache")
DECAYS = (0.85, 0.6, 0.95)
ROT_MIN = 10.0          # a team-mate with at least this many usual minutes counts as rotation (his absence = missing minutes)
RECENT_DAYS = 40        # a player whose last game for the team was within this many days is on tonight's candidate list
STR_ALPHA = 0.08        # team strength = exponentially weighted margin (walk-forward)
HOME_PTS = 2.5
FEATS_A = ["ew85", "ew6", "ew95", "last1", "last3", "sd", "gp", "prev", "stsh", "days_since", "team_missing", "miss_same",
           "avail_sum", "n_avail", "scaled", "rank", "exp_margin", "fav", "rest", "opp_rest", "tgn", "pgc", "base"]
FEATS_B = FEATS_A + ["starter_tonight"]
GBM = dict(max_iter=400, learning_rate=0.05, max_leaf_nodes=31, min_samples_leaf=40, loss="absolute_error", random_state=1)


def _pg(pos):
    p = (str(pos) or "F")[:1]
    return p if p in "GFC" else "F"


def _ew(a, dec):
    if len(a) == 0: return np.nan
    w = dec ** np.arange(len(a))[::-1]
    return float((w * a).sum() / w.sum())


class History:
    """Walks the box scores in date order; keeps every player's games and every team's strength / last game date."""

    def __init__(self):
        self.ph = {}           # pid -> list of (date ts, min, starter, team, season, pg)
        self.tstr = {}         # team -> strength (ew margin)
        self.tlast = {}        # team -> last game date
        self.tgn = {}          # (team, season) -> games played

    def player_feats(self, pid, season, d, tm):
        h_all = self.ph.get(pid, [])
        h = [x for x in h_all if x[4] == season]
        hp = [x for x in h_all if x[4] == season - 1]
        if not h and not hp: return None
        m = np.array([x[1] for x in h], float); s_ = np.array([x[2] for x in h], float)
        return dict(ew85=_ew(m, .85), ew6=_ew(m, .6), ew95=_ew(m, .95), last1=m[-1] if len(m) else np.nan,
                    last3=m[-3:].mean() if len(m) else np.nan, sd=m[-10:].std() if len(m) > 2 else np.nan, gp=len(m),
                    prev=np.mean([x[1] for x in hp]) if hp else np.nan, stsh=_ew(s_, .8),
                    days_since=(d - h[-1][0]).days if h else 99, same_team=int(bool(h_all) and h_all[-1][3] == tm),
                    pg=h_all[-1][5] if h_all else "F")

    def candidates(self, tm, d):
        return [pid for pid, h in self.ph.items() if h and h[-1][3] == tm and 0 <= (d - h[-1][0]).days <= RECENT_DAYS]

    def team_rows(self, tm, opp, is_home, d, season, cand, playing, starters=None, pos=None):
        """Feature rows for one team tonight. cand: candidate pids; playing: pids expected to play (the rest are out);
        starters: {pid: 0/1} when known."""
        feats = {}
        for pid in cand:
            f = self.player_feats(pid, season, d, tm)
            if f is None: continue
            if pos and pid in pos: f["pg"] = _pg(pos[pid])
            feats[pid] = f
        if not feats: return None
        F = pd.DataFrame.from_dict(feats, orient="index")
        F["base"] = F.ew85.fillna(F.prev * 0.9).fillna(10.0)
        F["play"] = F.index.isin(playing).astype(int)
        rot = (F.base >= ROT_MIN) & (F.same_team == 1)
        F["team_missing"] = F.loc[rot & (F.play == 0), "base"].sum()
        miss = {x: F.loc[rot & (F.play == 0) & (F.pg == x), "base"].sum() for x in "GFC"}
        F["miss_same"] = [miss[x] for x in F.pg]
        av = F[F.play == 1]
        F["avail_sum"] = av.base.sum(); F["n_avail"] = int((av.base >= ROT_MIN).sum())
        F["scaled"] = F.base * 240.0 / max(float(F.avail_sum.iloc[0]), 1.0)
        F["rank"] = F.base.rank(ascending=False)
        diff = self.tstr.get(tm, 0.0) - self.tstr.get(opp, 0.0) + (HOME_PTS if is_home else -HOME_PTS)
        F["exp_margin"] = abs(diff); F["fav"] = float(np.sign(diff))
        F["rest"] = min(5, (d - self.tlast[tm]).days) if tm in self.tlast else 5
        F["opp_rest"] = min(5, (d - self.tlast[opp]).days) if opp in self.tlast else 5
        F["tgn"] = self.tgn.get((tm, season), 0)
        F["pgc"] = F.pg.map({"G": 0, "F": 1, "C": 2}).fillna(1)
        F["starter_tonight"] = [float((starters or {}).get(p, np.nan)) for p in F.index]
        F["pid"] = F.index
        return F

    def add_game(self, gg, d, season):
        """gg: box rows of one game (both teams)."""
        for tm, tg in gg.groupby("team"):
            pts = tg.tpts.iloc[0]; opts = tg.opts.iloc[0]
            self.tstr[tm] = (1 - STR_ALPHA) * self.tstr.get(tm, 0.0) + STR_ALPHA * (pts - opts) if tm in self.tstr else STR_ALPHA * (pts - opts)
            self.tlast[tm] = d; self.tgn[(tm, season)] = self.tgn.get((tm, season), 0) + 1
        for r in gg.itertuples():
            if r.min > 0: self.ph.setdefault(r.pid, []).append((d, float(r.min), int(r.starter), r.team, season, _pg(r.pos)))


def _prep(df):
    b = df.copy()
    b["d"] = pd.to_datetime(b.date.astype(str))
    b["season_i"] = b.season.astype(int)
    b["tpts"] = np.where(b.is_home == 1, b.home_score, b.away_score)
    b["opts"] = np.where(b.is_home == 1, b.away_score, b.home_score)
    return b.sort_values(["d", "gid"])


def walk(df, until=None):
    """Steps through every game before `until` (YYYYMMDD); returns (History, training rows)."""
    b = _prep(df)
    if until: b = b[b.date.astype(str) < until]
    H = History(); rows = []
    for (gid, d), gg in b.groupby(["gid", "d"], sort=False):
        season = int(gg.season_i.iloc[0])
        for tm, tg in gg.groupby("team"):
            opp = tg.opp.iloc[0]; is_home = int(tg.is_home.iloc[0])
            playing = set(tg[tg["min"] > 0].pid)
            cand = set(playing) | set(H.candidates(tm, d))
            F = H.team_rows(tm, opp, is_home, d, season, cand, playing, starters=tg.set_index("pid").starter.to_dict(),
                            pos=tg.set_index("pid").pos.to_dict())
            if F is None: continue
            F["y"] = F.pid.map(tg.set_index("pid")["min"]).fillna(0.0)
            F["d"] = d
            rows.append(F[(F.play == 1) & ((F.gp >= 1) | F.prev.notna())])
        H.add_game(gg, d, season)
    return H, (pd.concat(rows, ignore_index=True) if rows else pd.DataFrame())


def get(df, asof):
    """Fitted (History, model_no_lineup, model_lineup) using games before asof (YYYYMMDD); cached per (asof, last box date)."""
    from sklearn.ensemble import HistGradientBoostingRegressor as HGB
    os.makedirs(CACHE, exist_ok=True)
    last = str(df[df.date.astype(str) < asof].date.max())
    path = os.path.join(CACHE, f"minutes_{asof}_{last}.pkl")
    if os.path.exists(path):
        try: return pickle.load(open(path, "rb"))
        except Exception: pass
    H, X = walk(df, asof)
    mA = HGB(**GBM).fit(X[FEATS_A], X.y)
    mB = HGB(**GBM).fit(X[FEATS_B], X.y)
    out = (H, mA, mB)
    pickle.dump(out, open(path, "wb"))
    return out


def predict_team(M, tm, opp, is_home, date8, season, pids, out_pids, starters=None, pos=None):
    """Minutes if he plays, for every pid in pids (tonight's healthy players). out_pids: team-mates ruled out.
    starters: {pid: 1/0} for tonight's expected lineup (used only when 5 starters are known). Returns {pid: minutes}."""
    H, mA, mB = M
    d = pd.Timestamp(str(date8))
    cand = set(pids) | set(out_pids) | set(H.candidates(tm, d))
    playing = set(pids)
    F = H.team_rows(tm, opp, is_home, d, int(season), cand, playing, starters=starters, pos=pos)
    if F is None: return {}
    F = F[F.play == 1]
    known = starters and sum(1 for p in pids if starters.get(p) == 1) >= 5
    if known:
        F["starter_tonight"] = F.starter_tonight.fillna(0.0)
        pred = mB.predict(F[FEATS_B])
    else:
        pred = mA.predict(F[FEATS_A])
    return dict(zip(F.pid, np.clip(pred, 0, 44)))
