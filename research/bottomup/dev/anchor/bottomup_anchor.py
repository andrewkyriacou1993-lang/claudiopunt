#!/usr/bin/env python3
"""
ClaudioPunt bottom-up NBA model: player minutes x per-possession rates -> player props -> team totals -> game lines.

  python3 bottomup.py build   raw/fullbox_*.psv                      -> cache/boxes.pkl (parsed player-games + possessions)
  python3 bottomup.py project --date 2026-11-10 --slate slate.csv [--injuries injuries.csv] [--sims 20000]
                                                                     -> out/<date>_players.csv, out/<date>_games.csv
  python3 bottomup.py backtest --from 2026-10-28 --to 2026-11-08 [--odds odds_archive.csv]
                                                                     -> out/backtest_players.csv, out/backtest_games.csv + summary

Data: full ESPN box scores (collect_fullbox.js / collect_fullbox_export.js) for 2025-26 and 2026-27.
slate.csv columns: date, away, home, spread_home (bookie line, home margin negative = home favourite; blank ok), total (blank ok)
injuries.csv columns: player, team, status (Out / Doubtful / Questionable / Probable)   (ESPN codes: BKN CHA PHX GS NO NY SA UTAH WSH)

How it works (every number below is a starting setting, to be fitted on the 9-22 Nov data drive):
  possessions   team poss per game = FGA - OREB + TOV + 0.44 FTA (both teams averaged); pace = poss per 48 min
  player rates  per 100 "player possessions" (team poss x his share of team minutes), each stat exponentially weighted
                over his games (HALF_LIFE games) and shrunk toward last season / league by RATE_K possessions
  minutes       recency-weighted mean (MIN_DECAY) with sd from his own spread; OUT team-mates' minutes are re-shared
                to the healthy players on that team in proportion to their current minutes (cap MAX_MIN), spread
                over the whole rotation; blowout trim from the spread (same rule as props_model.py)
  team offence  points = sum(player minutes/48 x pace x pts per poss), scaled by the opponent's defensive factor
                (opp points allowed per poss vs league, shrunk) and the home edge
  simulation    Monte Carlo: minutes ~ normal, player possessions follow, each count stat ~ negative binomial around
                his rate; team points = sum of players; outputs P(over line) for every player stat and the
                spread / total / moneyline distribution of each game
"""
import argparse, csv, glob, math, os, sys, unicodedata
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache"); OUT = os.path.join(HERE, "out")
SEASON_START = {"2025": "20241022", "2026": "20251020", "2027": "20261020"}   # season label = the year it ends
STATS = ["pts", "reb", "ast", "tpm", "tpa", "fga", "fta", "stl", "blk", "tov", "oreb"]
PROP_STATS = ["pts", "reb", "ast", "tpm", "pra", "stl", "blk"]
# --- settings (unfitted defaults, see docstring) ---
HALF_LIFE = 12            # games: weight of a game k games ago = 0.5^(k/HALF_LIFE) for per-poss rates
RATE_K = 600              # player-possessions of prior weight on rates (prior = last season, else league by role)
MIN_DECAY = 0.78          # minutes recency weight per game (close to props_model's 0.75)
MIN_PRIOR_GAMES = 1.0     # last season's minutes weigh one game
MIN_SD_FLOOR, MIN_SD_CAP = 3.0, 9.0
MAX_MIN = 38.0
FRINGE_MIN = 14.0         # players under this many usual minutes are the first to lose them when the sheet is over 240
OFF_SCALE = 1.0           # residual league scoring scale on top of lg["season_scale"] (data-driven, see fit()); refit at the review
HOME_EDGE = 2.6           # points per game (2025-26 league figure is ~2.3-2.8)
PACE_K = 10               # games of prior on team pace
DEF_K = 12                # games of prior on team defensive factor
NEW_PLAYER_SCALE = 0.75   # a player with no NBA history is priced at 75% of the league per-possession rate
NEW_K = 300               # player-possessions of weight on that league prior
# extra-Poisson spread: var = mu + c mu^2  (c fitted later; these give pts sd ~7.5 at 25 ppg, reb sd ~4.5 at 10)
NB_C = {"pts": 0.06, "reb": 0.10, "ast": 0.10, "tpm": 0.10, "stl": 0.10, "blk": 0.10}
ROTATION_GAMES = 5        # a player counts as on the roster if he played in one of the team's last 5 games
ONOFF_K = 400             # player-possessions of shrink on a with/without-teammate rate ratio
ONOFF_GAMMA = 0.0         # tested 9 Nov 2026 (hindsight, 10 dates): no gain at 0.5 / 1.0 -> off; factors still logged (oo_* columns)
ROLE_K = 0.0              # starter / bench split minutes: tested 9 Nov 2026 with the true role known - no gain (min MAE 4.181 -> 4.179), off
ONOFF_MIN_OUT = 20.0      # a teammate counts as a meaningful absence if his usual minutes are at least this
SCALE_DAYS, SCALE_K = 10, 3000   # season scale window (days) and shrink weight (points)
DVP_K = 2500              # player-possessions of prior weight on a defence's per-position allowance (prior = last season, else 1.0)
DVP_GAMMA = {"pts": 0.0, "reb": 0.0, "ast": 0.0, "tpm": 0.0, "stl": 0.0, "blk": 0.0}   # how much of the allowance factor is applied.
WO_K = 2.0                # "minutes without X": games this season the out player(s) missed count against WO_K games of the player's normal minutes
WO_MIN_OUT = 20.0         # an out player with at least this many usual minutes changes teammates' minutes / roles
DVP_K_ROLE = 2500         # prior weight of the G/F/C factor on the finer role factor (G-play / G-wing / F-stretch / F-inside / C-stretch / C-paint)
ROLE_TPA_SHARE = 0.30     # a forward / centre taking 30%+ of his shots from three is "stretch"
                          # Tested 9 Nov 2026 on 23 hindsight dates: no gain at 0.3-0.6 / 0.5-1.0 (reb -0.005 MAE, pts/ast slightly worse),
                          # so it is OFF; the factors are still computed and written to the players file (dvp_* columns) for the review
ENV_SD = 0.055             # shared scoring environment per game (both teams), sets the correlation of the two scores
USAGE_K = 15               # Gamma shape of a player's share of the team's shots (lower = more wobble, more teammate anti-correlation)
MIN_NOISE = 0.85           # multiplier on the player's minutes sd in the sims (box data: rotation minutes residual sd 5.7)
GAME_SHRINK = 0.85         # game-line calibration: summed player sims run ~15% too wide on margin / total vs the box data (13.5 / 18.5)
                           # (fitted 9 Nov 2026: with these three the player marginal sd, teammate corr -0.046 and team sd 13.5 all match)
MARGIN_SD, TOTAL_SD = 13.5, 18.5   # reference values (box data); game lines now come from the summed player sims
STATUS_PLAY = {"Out": 0.0, "Doubtful": 0.15, "Questionable": 0.55, "Probable": 0.92, "Day-To-Day": 0.5, "": 1.0}
NBA30 = set("ATL BOS BRK CHI CHO CLE DAL DEN DET GSW HOU IND LAC LAL MEM MIA MIL MIN NOP NYK OKC ORL PHI PHO POR SAC SAS TOR UTA WAS".split())
# ---- fitted settings override the defaults above (tune.py writes tuned.json; 9 Nov 2026 fit on 23 test dates)
import json as _json
if os.path.exists(os.path.join(HERE, "tuned.json")):
    for _k, _v in _json.load(open(os.path.join(HERE, "tuned.json"))).items():
        globals()[_k] = _v
TEAM_FIX = {"BKN": "BRK", "CHA": "CHO", "PHX": "PHO", "GS": "GSW", "NO": "NOP", "NY": "NYK", "SA": "SAS", "UTAH": "UTA", "WSH": "WAS"}


def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower().replace(".", "").replace("'", "")
    for suf in (" jr", " sr", " iii", " ii", " iv"):
        if s.endswith(suf): s = s[: -len(suf)]
    return " ".join(s.split())


def team(t): return TEAM_FIX.get(t, t)


def season_of(date8):
    for yr in sorted(SEASON_START, reverse=True):
        if date8 >= SEASON_START[yr]: return yr
    return min(SEASON_START)


def posgroup(p):
    p = (p or "F").upper()
    return "G" if p.startswith(("PG", "SG", "G")) else "C" if p.startswith("C") else "F"


def role_of(pg, ast_rate, lg_g_ast, tpa_share):
    """Finer matchup role from the player's own profile (ESPN box scores only give G / F / C): guards split by playmaking
    (assists per possession above the league guard rate = G-play, else G-wing), forwards and centres by shot diet
    (ROLE_TPA_SHARE of attempts from three = stretch, else inside / paint)."""
    if pg == "G": return "G-play" if ast_rate >= lg_g_ast else "G-wing"
    if pg == "C": return "C-stretch" if tpa_share >= ROLE_TPA_SHARE else "C-paint"
    return "F-stretch" if tpa_share >= ROLE_TPA_SHARE else "F-inside"


# ------------------------------------------------------------------ build
def num(x):
    x = (x or "").strip() if isinstance(x, str) else x
    try: return int(float(x))
    except (ValueError, TypeError): return 0


def build(paths):
    rows = []
    for p in paths:
        for ln in open(p, encoding="utf-8"):
            f = ln.rstrip("\n").split("|")
            if len(f) < 26: continue
            gid, date, away, home, asc, hsc, aid, name, tm, pos, starter, dnp = f[:12]
            mins, fg, tp, ft, oreb, dreb, reb, ast, stl, blk, tov, pf, pm, pts = f[12:26]
            def num(x):
                x = (x or "").strip()
                try: return int(float(x))
                except ValueError: return 0
            def pair(x):
                a, b = (x.split("-") + ["0"])[:2]; return num(a), num(b)
            fgm, fga = pair(fg); tpm, tpa = pair(tp); ftm, fta = pair(ft)
            i = num
            rows.append(dict(gid=gid, date=date, away=team(away), home=team(home), away_score=i(asc), home_score=i(hsc),
                             pid=aid, name=name, team=team(tm), pos=pos, starter=int(starter or 0), dnp=int(dnp or 0),
                             min=i(mins), fgm=fgm, fga=fga, tpm=tpm, tpa=tpa, ftm=ftm, fta=fta, oreb=i(oreb), dreb=i(dreb),
                             reb=i(reb), ast=i(ast), stl=i(stl), blk=i(blk), tov=i(tov), pts=i(pts)))
    df = pd.DataFrame(rows)
    df = df.drop_duplicates(["gid", "pid"], keep="last")      # a re-exported game replaces the earlier rows
    df = df[(df.dnp == 0) & df.team.isin(NBA30) & df.home.isin(NBA30) & df.away.isin(NBA30)].copy()
    df["opp"] = np.where(df.team == df.home, df.away, df.home)
    df["is_home"] = (df.team == df.home).astype(int)
    df["season"] = df.date.map(season_of)
    # team-game aggregates -> possessions and pace
    tg = df.groupby(["gid", "team"]).agg(fga=("fga", "sum"), oreb=("oreb", "sum"), tov=("tov", "sum"), fta=("fta", "sum"),
                                         tmin=("min", "sum"), tpts=("pts", "sum")).reset_index()
    tg["poss_raw"] = tg.fga - tg.oreb + tg.tov + 0.44 * tg.fta
    game_poss = tg.groupby("gid").poss_raw.mean().rename("poss")       # both teams' estimate averaged
    game_min = tg.groupby("gid").tmin.max().rename("gmin")
    tg = tg.join(game_poss, on="gid").join(game_min, on="gid")
    tg["pace"] = tg.poss * 240 / tg.gmin.clip(lower=240)               # poss per 48 min
    df = df.merge(tg[["gid", "team", "poss", "gmin", "pace", "tpts"]], on=["gid", "team"])
    df["pposs"] = df.poss * df["min"] / (df.gmin / 5)                   # player possessions (team poss x share of a 5-man slot)
    df["pra"] = df.pts + df.reb + df.ast
    # play-by-play on-court data (collect_pbp.js), when exported: raw/pbp_*.psv
    pb = []
    for p in sorted(glob.glob(os.path.join(HERE, "raw", "pbp_*.psv"))):
        for ln in open(p, encoding="utf-8"):
            f = ln.rstrip("\n").split("|")
            if len(f) < 19: continue
            pb.append(dict(gid=f[0], pid=f[3], sec_on=num(f[5]), oposs=num(f[6]), dposs=num(f[7]), pts_for=num(f[8]), pts_against=num(f[9]),
                           fga_on=num(f[10]), fta_on=num(f[11]), tov_on=num(f[12])))
    if pb:
        PB = pd.DataFrame(pb).drop_duplicates(["gid", "pid"], keep="last")
        df = df.merge(PB, on=["gid", "pid"], how="left")
        have = df.oposs.notna()
        # possessions on court (play-by-play) replace the minutes-share proxy where we have them; the proxy stays elsewhere
        df["pposs_proxy"] = df.pposs
        df.loc[have, "pposs"] = df.loc[have, "oposs"].clip(lower=0.5)
        df["usage"] = np.where(have, (df.fga + 0.44 * df.fta + df.tov) / np.maximum(df.fga_on + 0.44 * df.fta_on + df.tov_on, 1), np.nan)
        print(f"build: play-by-play possessions for {int(have.sum())} of {len(df)} player-games "
              f"(proxy vs pbp possessions: corr {np.corrcoef(df.loc[have, 'pposs_proxy'], df.loc[have, 'oposs'])[0,1]:.3f}, "
              f"mean ratio {float((df.loc[have, 'oposs'] / df.loc[have, 'pposs_proxy'].clip(lower=1)).mean()):.3f})")
    os.makedirs(CACHE, exist_ok=True)
    df.to_pickle(os.path.join(CACHE, "boxes.pkl"))
    print(f"build: {df.gid.nunique()} games, {len(df)} player-games, {df.date.min()}..{df.date.max()}")
    return df


def load_boxes():
    return pd.read_pickle(os.path.join(CACHE, "boxes.pkl"))


# ------------------------------------------------------------------ fitting (everything strictly before `asof`)
def fit(df, asof):
    """asof: YYYYMMDD US date; uses games with date < asof. Returns (players, teams, league) tables."""
    d = df[df.date < asof]
    cur = season_of(asof)
    prev = str(int(cur) - 1)
    lg = {}
    dc = d[d.season == cur]
    base = dc if len(dc) > 3000 else d
    lg["pace"] = base.drop_duplicates("gid").pace.mean()
    lg["ppp"] = base.groupby(["gid", "team"]).first().tpts.sum() / base.groupby(["gid", "team"]).first().poss.sum()
    # season scale (empirical, walk-forward): over the last SCALE_DAYS completed days before asof, actual points of every
    # player-game divided by what his fitted rate x his actual possessions would give; shrunk toward 1 with SCALE_K points
    # of weight. Catches a league scoring less per possession than the prior season (player rates are shrunk toward last
    # season by RATE_K, which otherwise runs the projections hot). Computed after the player table below.
    lg["season_scale"] = 1.0
    for s in STATS:
        lg[s] = base[s].sum() / base.pposs.sum()
    # ---- team pace & defence (points allowed per poss vs league), recency-weighted, shrunk
    teams = {}
    tgs = d.groupby(["gid", "team", "opp", "date"]).agg(poss=("poss", "first"), pace=("pace", "first"), pts=("tpts", "first")).reset_index()
    opp_pts = tgs.set_index(["gid", "team"]).pts
    tgs["allowed"] = [opp_pts.get((g, o), np.nan) for g, o in zip(tgs.gid, tgs.opp)]
    for t, g in tgs.groupby("team"):
        g = g.sort_values("date")
        gc = g[g.date >= SEASON_START[cur]]; gp = g[(g.date < SEASON_START[cur])]
        w = 0.85 ** np.arange(len(gc))[::-1]
        def wmean(x, prior, k):
            return (np.sum(w * x) + k * prior) / (w.sum() + k)
        pace_prior = gp.pace.mean() if len(gp) > 10 else lg["pace"]
        def_prior = (gp.allowed.sum() / gp.poss.sum()) / lg["ppp"] if len(gp) > 10 else 1.0
        teams[t] = dict(pace=wmean(gc.pace.values, pace_prior, PACE_K) if len(gc) else pace_prior,
                        deff=wmean((gc.allowed / gc.poss / lg["ppp"]).values, def_prior, DEF_K) if len(gc) else def_prior,
                        games=len(gc), recent_from=(sorted(g.date.unique())[-ROTATION_GAMES:] or ["0"])[0])
    # ---- defence vs position: what each defence allows per player-possession to G / F / C, relative to league, per stat
    d = d.assign(pg=d.pos.map(posgroup))
    dvp = {}
    lgpos = {}
    for pg_, g in d[d.season == cur].groupby("pg"):
        lgpos[pg_] = {st: g[st].sum() / max(g.pposs.sum(), 1) for st in ("pts", "reb", "ast", "tpm")}
    if not lgpos:
        for pg_, g in d.groupby("pg"):
            lgpos[pg_] = {st: g[st].sum() / max(g.pposs.sum(), 1) for st in ("pts", "reb", "ast", "tpm")}
    for (opp_, pg_), g in d.groupby(["opp", "pg"]):
        gc = g[g.season == cur]; gp = g[g.season == prev]
        f = {}
        for st in ("pts", "reb", "ast", "tpm"):
            lr = lgpos.get(pg_, {}).get(st, 0) or 1e-9
            prior = (gp[st].sum() / max(gp.pposs.sum(), 1)) / lr if gp.pposs.sum() > 2000 else 1.0
            f[st] = (gc[st].sum() / lr + DVP_K * prior) / (gc.pposs.sum() + DVP_K)
        dvp[(opp_, pg_)] = f
    lg["dvp"] = dvp
    # finer roles: each player's role from his own season (+ last season) profile, then what each defence allows per role,
    # shrunk toward its G / F / C factor (DVP_K_ROLE). Role factors are relative to the role's own league rate.
    lg_g_ast = (d[(d.pg == "G") & (d.season == cur)].ast.sum() / max(d[(d.pg == "G") & (d.season == cur)].pposs.sum(), 1)) if (d.pg == "G").any() else 0.05
    prof = d.groupby("pid").agg(pg=("pg", "last"), ast=("ast", "sum"), pposs=("pposs", "sum"), tpa=("tpa", "sum"), fga=("fga", "sum"))
    roles = {pid: role_of(r.pg, r.ast / max(r.pposs, 1), lg_g_ast, r.tpa / max(r.fga, 1)) for pid, r in prof.iterrows()}
    lg["roles"] = roles
    d = d.assign(role=d.pid.map(roles))
    lgrole = {}
    for rl, g in d[d.season == cur].groupby("role"):
        lgrole[rl] = {st: g[st].sum() / max(g.pposs.sum(), 1) for st in ("pts", "reb", "ast", "tpm")}
    dvp_role = {}
    for (opp_, rl), g in d[d.season == cur].groupby(["opp", "role"]):
        base = dvp.get((opp_, rl.split("-")[0]), {})
        f = {}
        for st in ("pts", "reb", "ast", "tpm"):
            lr = lgrole.get(rl, {}).get(st, 0) or 1e-9
            f[st] = (g[st].sum() / lr + DVP_K_ROLE * base.get(st, 1.0)) / (g.pposs.sum() + DVP_K_ROLE)
        dvp_role[(opp_, rl)] = f
    lg["dvp_role"] = dvp_role
    # ---- players
    players = {}
    for pid, g in d.groupby("pid"):
        g = g.sort_values("date")
        gc = g[g.season == cur]; gp = g[g.season == prev]
        last = g.iloc[-1]
        rec = dict(pid=pid, name=last["name"], team=last.team, pos=last.pos, games=len(gc), last_date=last.date)
        # minutes: recency weighted, last season = one game
        if len(gc):
            w = MIN_DECAY ** np.arange(len(gc))[::-1]
            prior_min = gp["min"].mean() if len(gp) >= 5 else np.average(gc["min"], weights=w)
            mu = (np.sum(w * gc["min"].values) + MIN_PRIOR_GAMES * prior_min) / (w.sum() + MIN_PRIOR_GAMES)
            sd = float(np.sqrt(np.average((gc["min"].values - mu) ** 2, weights=w))) if len(gc) > 2 else 6.0
            starter = float(np.average(gc.starter.values, weights=w))
        elif len(gp):
            mu, sd, starter = gp["min"].mean() * 0.9, 7.0, gp.starter.mean()
        else:
            continue
        rec.update(min_mu=float(mu), min_sd=float(min(MIN_SD_CAP, max(MIN_SD_FLOOR, sd))), starter=starter)
        # role splits (this season): minutes as a starter and as a reserve, each shrunk toward his overall minutes
        for role, flag in (("start", 1), ("bench", 0)):
            gr = gc[gc.starter == flag]
            if len(gr):
                wr_ = MIN_DECAY ** np.arange(len(gr))[::-1]
                m_ = float(np.sum(wr_ * gr["min"].values) / wr_.sum()); n_ = float(wr_.sum())
                rec[f"min_{role}"] = (m_ * n_ + mu * ROLE_K) / (n_ + ROLE_K) if ROLE_K > 0 else mu
            else:
                rec[f"min_{role}"] = mu
        # per-possession rates: weighted this season, shrunk to last season (then league)
        wr = 0.5 ** (np.arange(len(gc))[::-1] / HALF_LIFE) if len(gc) else np.array([])
        pp_cur = float(np.sum(wr * gc.pposs.values)) if len(gc) else 0.0
        pp_prev = float(gp.pposs.sum())
        for s in STATS:
            cur_sum = float(np.sum(wr * gc[s].values)) if len(gc) else 0.0
            if pp_prev > 300:
                prior = gp[s].sum() / pp_prev
                k = RATE_K * RATE_K_MULT.get(s, 1.0)
            else:
                # no NBA history in our data: league rate, scaled down for a true newcomer (few games), with its own weight
                prior = lg[s] * (NEW_PLAYER_SCALE if len(gc) < 10 else 1.0)
                k = NEW_K
            rec[s] = (cur_sum + k * prior) / (pp_cur + k)
        rec["pposs_w"] = pp_cur
        # own-variance for minutes already; keep usage markers
        players[pid] = rec
    P = pd.DataFrame(players.values())
    lg["log"] = d[["gid", "date", "team", "pid", "min", "pposs", "pts", "reb", "ast", "tpm", "starter", "season"]]
    recent_days = sorted(dc.date.unique())[-SCALE_DAYS:]
    if len(recent_days) >= 3 and len(P):
        rr = dc[dc.date.isin(recent_days)].merge(P[["pid", "pts"]].rename(columns={"pts": "rate"}), on="pid")
        rr = rr[rr["min"] >= 10]
        pred = float((rr.rate * rr.pposs).sum()); act = float(rr.pts.sum())
        if pred > 0:
            lg["season_scale"] = (act + SCALE_K) / (pred + SCALE_K)
    lg["asof"] = asof
    if USE_LEARNED_MIN:
        import minutes_model
        lg["minutes_model"] = minutes_model.get(df, asof)
    return P, teams, lg


# ------------------------------------------------------------------ projection for one slate
def load_rotowire(path):
    """RotoWire lineups file (collect_rwlineups.js: ###RWLINEUPS / ###RWMIN) -> {(norm name, team): dict(proj, lo, hi, stdev,
    inj, slot, play_pct, lineup)}. Missing file -> {}."""
    out = {}
    if not path or not os.path.exists(path): return out
    sec, hdr = None, None
    for ln in open(path, encoding="utf-8", errors="replace"):
        ln = ln.rstrip("\n")
        if ln.startswith("###"): sec = ln[3:].split()[0]; hdr = None; continue
        if not ln.strip() or sec not in ("RWLINEUPS", "RWMIN"): continue
        if hdr is None: hdr = ln.split("|"); continue
        r = dict(zip(hdr, ln.split("|")))
        k = (norm(r.get("player", "")), team(r.get("team", "")))
        d = out.setdefault(k, dict(proj=None, lo=None, hi=None, stdev=None, inj="", slot="", play_pct=None, lineup=""))
        F = lambda v: float(v) if v not in ("", None) else None
        if sec == "RWLINEUPS":
            d["lineup"] = r.get("lineup", "")
            if r.get("slot") != "MNP" or not d["slot"]: d["slot"] = r.get("slot", "")
            if r.get("inj"): d["inj"] = r["inj"]
            if F(r.get("play_pct")) is not None: d["play_pct"] = F(r["play_pct"])
        else:
            if "ERROR" in r.get("player", ""): continue
            d.update(proj=F(r.get("proj")), lo=F(r.get("min")), hi=F(r.get("max")), stdev=F(r.get("stdev")))
            if r.get("inj") not in ("", "No", None) and not d["inj"]: d["inj"] = r["inj"]
            if not d["slot"]: d["slot"] = r.get("slot", "")
    return out


RW_INJ = {"Ques": "Questionable", "Questionable": "Questionable", "GTD": "Questionable", "Doubt": "Doubtful", "Doubtful": "Doubtful",
          "Out": "Out", "OFS": "Out", "Prob": "Probable", "Probable": "Probable"}
MIN_RW_W = 0.0
USE_LEARNED_MIN = os.environ.get("LEARNED_MIN", "0") == "1"
RW_W = 0.6                 # weight of RotoWire's projected minutes vs the model's own (unfitted; tune on the drive)
RW_STD_MAX = 14.5          # RotoWire stdev 15 = "no range"
# short night (ratio to usual minutes < 0.5: foul trouble, knock, ejection, blowout) by usual-minutes band, measured on
# 26k player-games 2025-27; on a short night minutes ~ U(5%, 50%) of the usual
SHORT_P = [(10, 0.24), (16, 0.20), (22, 0.085), (28, 0.031), (34, 0.016), (99, 0.011)]


def short_prob(m):
    for hi, p in SHORT_P:
        if m <= hi: return p
    return 0.011


def minutes_without(lg, tm, out_pids, healthy_pids):
    """Role / minutes changes from outs (Andrew, 9 Nov 2026): for each healthy player, his minutes and starts in THIS season's
    games of this team that the out players missed (every out under 8 minutes), most recent first, recency weighted.
    Returns {pid: (mean_min, start_share, n_games)}; empty when there is no such game."""
    L = lg.get("log")
    if L is None or not out_pids: return {}
    T = L[(L.team == tm) & (L.season == L.season.max())]
    if not len(T): return {}
    g_out = T[T.pid.isin(out_pids)].groupby("gid")["min"].max()
    games_without = sorted(set(T.gid.unique()) - set(g_out[g_out >= 8].index), key=lambda g: T[T.gid == g].date.iloc[0], reverse=True)
    if not games_without: return {}
    W = T[T.gid.isin(games_without)]
    out = {}
    for pid in healthy_pids:
        h = W[W.pid == pid].sort_values("date", ascending=False)
        if not len(h): continue
        w = MIN_DECAY ** np.arange(len(h))
        out[pid] = (float(np.average(h["min"].values, weights=w)), float(np.average(h.starter.values, weights=w)), len(h))
    return out


def onoff_factors(lg, P, tm, out_pids, healthy_pids):
    """For each healthy player: ratio of his per-possession rate in this team's games WITHOUT the out players (all of them
    under 8 minutes) to his rate WITH them, shrunk toward 1 with ONOFF_K possessions on each side. {pid: {stat: factor}}."""
    L = lg.get("log")
    if L is None or not out_pids: return {}
    T = L[L.team == tm]
    if not len(T): return {}
    g_out = T[T.pid.isin(out_pids)].groupby("gid")["min"].max()
    games_without = set(T.gid.unique()) - set(g_out[g_out >= 8].index)        # the outs played < 8 min (or not at all)
    games_with = set(g_out[g_out >= 8].index)
    out = {}
    for pid in healthy_pids:
        h = T[T.pid == pid]
        a = h[h.gid.isin(games_without)]; b = h[h.gid.isin(games_with)]
        if a.pposs.sum() < 60 or b.pposs.sum() < 60: continue
        f = {}
        for st in ("pts", "reb", "ast", "tpm"):
            ra = (a[st].sum() + 1e-9) / a.pposs.sum(); rb = (b[st].sum() + 1e-9) / b.pposs.sum()
            w = (a.pposs.sum() * b.pposs.sum() / (a.pposs.sum() + b.pposs.sum())) / ((a.pposs.sum() * b.pposs.sum() / (a.pposs.sum() + b.pposs.sum())) + ONOFF_K)
            f[st] = float(np.clip((ra / rb) ** (w * ONOFF_GAMMA), 0.7, 1.4)) if rb > 0 else 1.0
        out[pid] = f
    return out


def project(P, teams, lg, slate, injuries, sims=20000, seed=7, rotowire=None, roles_override=None):
    """slate: list of dict(date, away, home, spread_home, total). injuries: {(norm name, team): status}.
    rotowire: load_rotowire() dict or None. Returns (player rows, game rows).
    Props are priced conditional on the player playing (void otherwise); team points mix over play / no-play."""
    rng = np.random.default_rng(seed)
    RW = rotowire or {}
    roles_override = roles_override or {}      # {(norm name, team): "start"|"bench"} when known without RotoWire (tests, confirmed lineups)
    prow, grow = [], []
    for g in slate:
        a, h = team(g["away"]), team(g["home"])
        spread = float(g.get("spread_home") or 0.0)
        ta, th = teams.get(a, dict(pace=lg["pace"], deff=1.0)), teams.get(h, dict(pace=lg["pace"], deff=1.0))
        pace = (ta["pace"] + th["pace"] - lg["pace"]) * float(g.get("_pace_mult", 1.0))
        sides = {}
        for tm, opp, is_home in ((a, h, 0), (h, a, 1)):
            T = teams.get(tm, {})
            roster = P[(P.team == tm) & (P.last_date >= T.get("recent_from", "0"))].copy()
            # RotoWire: status, play chance, projected minutes
            rw = [RW.get((norm(n), tm)) for n in roster.name]
            st = []
            for n, d in zip(roster.name, rw):
                s_ = injuries.get((norm(n), tm), "")
                if d and d.get("inj") in RW_INJ and (not s_ or RW_INJ[d["inj"]] == "Out"): s_ = RW_INJ[d["inj"]]
                st.append(s_)
            roster["status"] = st
            roster["play"] = [(d["play_pct"] / 100 if d and d.get("play_pct") is not None and s_ not in ("Out",) and d["play_pct"] < 100
                               else STATUS_PLAY.get(s_, 1.0)) for s_, d in zip(st, rw)]
            roster["rw_proj"] = [d["proj"] if d else None for d in rw]
            roster["rw_sd"] = [d["stdev"] if d and d.get("stdev") is not None and d["stdev"] < RW_STD_MAX else None for d in rw]
            roster["rw_slot"] = [d["slot"] if d else "" for d in rw]
            roster["role_tonight"] = [("start" if d["slot"] in ("PG", "SG", "SF", "PF", "C", "G", "F") else "bench" if d["slot"] == "BE" else "") if d else
                                      roles_override.get((norm(n), tm), "") for d, n in zip(rw, roster.name)]
            roster = roster[(roster.min_mu > 0.5) | roster.rw_proj.fillna(0).gt(0)]
            healthy = roster[roster.play > 0].copy()
            if not len(healthy): continue
            # minutes prior: model's recency-weighted minutes blended with RotoWire's projection where it exists
            mm = healthy.min_mu.values.astype(float)
            if ROLE_K > 0 and "role_tonight" in healthy.columns:
                rt = healthy.role_tonight.values
                mm = np.where(rt == "start", healthy.min_start.values, np.where(rt == "bench", healthy.min_bench.values, mm)).astype(float)
            # outs tonight: what each teammate's minutes and role looked like in this season's games the out players missed
            big_outs = roster[(roster.play == 0) & (roster.min_mu >= WO_MIN_OUT)].pid.tolist()
            wo = minutes_without(lg, tm, big_outs, healthy.pid.tolist()) if big_outs else {}
            healthy["min_without"] = [round(wo[p][0], 1) if p in wo else np.nan for p in healthy.pid]
            healthy["games_without"] = [wo[p][2] if p in wo else 0 for p in healthy.pid]
            healthy["outs_tonight"] = ", ".join(P.set_index("pid").name.get(p, p) for p in big_outs)
            if wo:
                n_ = np.array([wo[p][2] if p in wo else 0 for p in healthy.pid], float)
                m_ = np.array([wo[p][0] if p in wo else 0 for p in healthy.pid], float)
                s_ = np.array([wo[p][1] if p in wo else 0 for p in healthy.pid], float)
                mm = (mm * WO_K + m_ * n_) / (WO_K + n_)
                healthy["starter"] = (healthy.starter.values * WO_K + s_ * n_) / (WO_K + n_)
            learned = False
            MM = lg.get("minutes_model")
            if MM is not None:
                import minutes_model
                outs_ids = roster[roster.play == 0].pid.tolist()
                rt_ = healthy.role_tonight.values if "role_tonight" in healthy.columns else [""] * len(healthy)
                starters = {p: (1 if r == "start" else 0) for p, r in zip(healthy.pid, rt_) if r in ("start", "bench")}
                pred = minutes_model.predict_team(MM, tm, opp, is_home, lg["asof"], int(season_of(lg["asof"])), healthy.pid.tolist(),
                                                  outs_ids, starters, dict(zip(roster.pid, roster.pos)))
                lm = np.array([pred.get(p, np.nan) for p in healthy.pid], float)
                if np.isfinite(lm).sum() >= 5:
                    mm = np.where(np.isfinite(lm), lm, mm); learned = True
            rw_w = MIN_RW_W if learned else RW_W
            rwp = healthy.rw_proj.values
            has = np.array([x is not None and not (isinstance(x, float) and np.isnan(x)) for x in rwp])
            exp = mm.copy()
            exp[has] = rw_w * np.array([float(x) for x in rwp[has]]) + (1 - rw_w) * mm[has]
            sd = healthy.min_sd.values.astype(float).copy()
            rws = healthy.rw_sd.values
            for i, x in enumerate(rws):
                if x is not None and not (isinstance(x, float) and np.isnan(x)): sd[i] = max(sd[i], float(x))
            # fill the team's 240 minutes: trim the fringe first when over, scale up (under the cap) when under
            for _ in range(20):
                over = exp.sum() - 240.0
                if over < 0.05: break
                fringe = exp < FRINGE_MIN
                if not fringe.any() or exp[fringe].sum() < 1e-6: break
                cut = min(over, exp[fringe].sum() * 0.95)
                exp[fringe] = exp[fringe] * (1 - cut / exp[fringe].sum())
            cap = 44.0 if learned else MAX_MIN
            for _ in range(20):
                free = exp < cap - 1e-9
                short = 240.0 - exp.sum()
                if abs(short) < 0.05 or not free.any(): break
                exp[free] = exp[free] * (1 + short / exp[free].sum())
                exp = np.minimum(cap, np.maximum(0, exp))
            if exp.sum() > 0: exp = exp * (240.0 / exp.sum())
            fav_margin = 0.0 if learned else abs(spread)
            adj = np.ones_like(exp)
            adj[(exp >= 28) & (fav_margin > 6)] = 1 - 0.006 * (fav_margin - 6)
            adj[(exp < 18) & (fav_margin > 4)] = 1 + min(0.15, 0.009 * (fav_margin - 4))
            exp = exp * adj; exp = exp * (240.0 / exp.sum())
            healthy["exp_min"] = exp; healthy["sd_use"] = sd
            opp_def = (th if tm == a else ta)["deff"]
            dvp = lg.get("dvp", {}); dvpr = lg.get("dvp_role", {}); roles = lg.get("roles", {})
            healthy["role"] = [roles.get(pid, posgroup(p)) for pid, p in zip(healthy.pid, healthy.pos)]
            for st in ("pts", "reb", "ast", "tpm"):
                fac = np.array([dvpr.get((opp, rl), dvp.get((opp, posgroup(p)), {})).get(st, 1.0) for rl, p in zip(healthy.role, healthy.pos)])
                healthy[f"dvp_{st}_raw"] = fac
                healthy[f"dvp_{st}"] = fac ** DVP_GAMMA[st]
            # teammates out tonight: how each remaining player has produced in this team's games without them
            outs = roster[(roster.play == 0) & (roster.min_mu >= ONOFF_MIN_OUT)].pid.tolist()
            oo = onoff_factors(lg, P, tm, outs, healthy.pid.tolist()) if outs and ONOFF_GAMMA > 0 else {}
            for st in ("pts", "reb", "ast", "tpm"):
                healthy[f"oo_{st}"] = [oo.get(p, {}).get(st, 1.0) for p in healthy.pid]
            healthy["pts_pp"] = healthy.pts * opp_def * OFF_SCALE * lg.get("season_scale", 1.0) * healthy.dvp_pts * healthy.oo_pts \
                * float(g.get("_eff", {}).get(tm, 1.0))
            sides[tm] = dict(roster=healthy, opp=opp, is_home=is_home, outs=[P.set_index("pid").name.get(p, p) for p in outs])
        if len(sides) < 2: continue
        # ---- simulate
        # shared game environment: pace and a scoring factor both teams feel (refs, tempo, garbage time) -> the two
        # scores are positively correlated (box data: team sd 14.1, margin sd 13.5, total sd 18.5 => corr ~0.4)
        pace_s = rng.normal(pace, 3.0, sims).clip(85, 115)
        env = rng.normal(1.0, ENV_SD, sims).clip(0.6, 1.4)
        team_pts = {}
        for tm, S in sides.items():
            R = S["roster"]; n = len(R)
            plays = rng.random((sims, n)) < R.play.values[None, :]
            shortn = rng.random((sims, n)) < np.array([short_prob(m) for m in R.exp_min.values])[None, :]
            mins = rng.normal(R.exp_min.values, R.sd_use.values * MIN_NOISE, (sims, n)).clip(0, 44)
            mins = np.where(shortn, R.exp_min.values[None, :] * rng.uniform(0.05, 0.5, (sims, n)), mins)
            mins = mins * plays
            mins = mins * (240.0 / np.maximum(mins.sum(1, keepdims=True), 1.0))
            pposs = mins / 48.0 * pace_s[:, None]
            if RATE_SD > 0:   # parameter uncertainty: each player's true rate this game is unknown (one factor per player per sim)
                pposs = pposs * np.exp(rng.normal(-RATE_SD ** 2 / 2, RATE_SD, (sims, n)))
            # usage competition: the team's shots are shared out; a player's share wobbles (Gamma) but the team total holds,
            # so team-mates' scoring moves against each other (box data: teammate pts residual corr -0.04)
            base_pts = pposs * R.pts_pp.values[None, :]
            wob = rng.gamma(USAGE_K, 1.0 / USAGE_K, (sims, n))
            shared = base_pts * wob
            shared = shared * (base_pts.sum(1, keepdims=True) / np.maximum(shared.sum(1, keepdims=True), 1e-9))
            out = {}
            for s in ["pts", "reb", "ast", "tpm", "stl", "blk"]:
                if s == "pts": mu = shared * env[:, None]
                elif s in ("ast", "tpm"): mu = pposs * (R[s].values * R[f"dvp_{s}"].values * R[f"oo_{s}"].values)[None, :] * env[:, None]
                elif s == "reb": mu = pposs * (R.reb.values * R.dvp_reb.values * R.oo_reb.values)[None, :]
                else: mu = pposs * R[s].values[None, :]
                r = 1.0 / max(NB_C[s], 1e-3)
                p = r / (r + np.maximum(mu, 1e-6))
                out[s] = rng.negative_binomial(r, p)
            out["pra"] = out["pts"] + out["reb"] + out["ast"]
            out["_played"] = plays
            team_pts[tm] = out["pts"].sum(1).astype(float) + (HOME_EDGE / 2 if S["is_home"] else -HOME_EDGE / 2)
            for j, (_, pr) in enumerate(R.iterrows()):
                m = plays[:, j]
                if m.sum() < 50: continue
                rec = dict(date=g["date"], game=f"{a}@{h}", player=pr["name"], team=tm, opp=S["opp"], pos=pr.pos,
                           status=pr.status, play_pct=round(float(pr.play) * 100), slot=pr.rw_slot,
                           exp_min=round(float(pr.exp_min), 1), min_sd=round(float(pr.sd_use), 1),
                           rw_min=pr.rw_proj if pr.rw_proj is not None else "", starter_pct=round(float(pr.starter) * 100),
                           outs=pr.outs_tonight, min_without=pr.min_without, games_without=int(pr.games_without),
                           role=pr.role, dvp_pts=round(float(pr.dvp_pts_raw), 3), dvp_reb=round(float(pr.dvp_reb_raw), 3),
                           dvp_ast=round(float(pr.dvp_ast_raw), 3), dvp_tpm=round(float(pr.dvp_tpm_raw), 3), dvp_applied=DVP_GAMMA["pts"],
                           oo_pts=round(float(pr.oo_pts), 3), oo_reb=round(float(pr.oo_reb), 3), oo_ast=round(float(pr.oo_ast), 3),
                           teammates_out="; ".join(S.get("outs", [])))
                for s in PROP_STATS:
                    x = out[s][m, j]
                    rec[f"{s}_mean"] = round(float(x.mean()), 2)
                    rec[f"{s}_sd"] = round(float(x.std()), 2)
                    for q in (10, 25, 50, 75, 90):
                        rec[f"{s}_p{q}"] = int(np.percentile(x, q))
                prow.append(rec)
            sides[tm]["sim"] = out
        for tm in team_pts:
            team_pts[tm] = team_pts[tm].mean() + GAME_SHRINK * (team_pts[tm] - team_pts[tm].mean())
        margin = team_pts[h] - team_pts[a]
        total = team_pts[h] + team_pts[a]
        g["_game"] = dict(margin=margin, total=total)
        grow.append(dict(date=g["date"], game=f"{a}@{h}", away=a, home=h, pace=round(float(pace), 1),
                         proj_away=round(float(team_pts[a].mean()), 1), proj_home=round(float(team_pts[h].mean()), 1),
                         proj_margin_home=round(float(margin.mean()), 1), proj_total=round(float(total.mean()), 1),
                         p_home_win=round(float((margin > 0).mean()), 3),
                         line_spread_home=g.get("spread_home", ""), line_total=g.get("total", ""),
                         p_home_cover=round(float((margin + spread > 0).mean()), 3) if g.get("spread_home") not in ("", None) else "",
                         p_over=round(float((total > float(g["total"])).mean()), 3) if g.get("total") not in ("", None) else "",
                         margin_sd=round(float(margin.std()), 1), total_sd=round(float(total.std()), 1)))
        g["_sims"] = sides
    return pd.DataFrame(prow), pd.DataFrame(grow)


RATE_SD = float(os.environ.get("RATE_SD", "0"))
import json as _j2
RATE_K_MULT = _j2.loads(os.environ.get("RATE_K_MULT", "{}"))
for _k, _v in list(os.environ.items()):
    if _k.startswith("BU_") and _k[3:] in globals(): globals()[_k[3:]] = type(globals()[_k[3:]])(float(_v))
for _k, _v in os.environ.items():
    if _k.startswith("NBC_"): NB_C[_k[4:].lower()] = float(_v)
if os.environ.get("MIN_NOISE_X"): MIN_NOISE = MIN_NOISE * float(os.environ["MIN_NOISE_X"])
ANCHOR_W = 0.5      # share of the market-vs-model total gap taken by pace (all stats); the rest by points per possession


def project_anchored(P, teams, lg, slate, injuries, sims=20000, seed=7, rotowire=None, roles_override=None, w=ANCHOR_W):
    """Market-anchored projection (5 Dec 2026, after analytics.bet "My First Model"): each game with home_pts / away_pts
    targets (from the sharp spread + total, markets.market_lines) is first projected as usual; then possessions are scaled by
    (market total / model total) ** w for both teams (moves every counting stat), and each team's points per possession by
    whatever is left so its points match its market team total. Games without targets are left as they are."""
    p1, g1 = project(P, teams, lg, [dict(x) for x in slate], injuries, sims=max(2000, sims // 4), seed=seed, rotowire=rotowire,
                     roles_override=roles_override)
    first = {r.game: r for r in g1.itertuples()} if len(g1) else {}
    for g in slate:
        a, h = team(g["away"]), team(g["home"])
        r = first.get(f"{a}@{h}")
        if r is None or not g.get("home_pts") or not g.get("away_pts"): continue
        mt = float(g["home_pts"]) + float(g["away_pts"]); ot = float(r.proj_home) + float(r.proj_away)
        f_pace = (mt / ot) ** w
        g["_pace_mult"] = f_pace
        g["_eff"] = {h: float(g["home_pts"]) / (float(r.proj_home) * f_pace), a: float(g["away_pts"]) / (float(r.proj_away) * f_pace)}
    return project(P, teams, lg, slate, injuries, sims=sims, seed=seed, rotowire=rotowire, roles_override=roles_override)


def prob_over(sims_side, player, stat, line, side="Over"):
    """P(stat beats line | played) for a player from a projected game's sims."""
    if "_names" not in sims_side: sims_side["_names"] = {norm(n): j for j, n in reversed(list(enumerate(sims_side["roster"].name)))}
    j = sims_side["_names"].get(norm(player))
    if j is None: return None
    m = sims_side["sim"]["_played"][:, j]
    if m.sum() < 50: return None
    x = sims_side["sim"][stat][m, j]
    return float((x > line).mean()) if side == "Over" else float((x < line).mean())





def joint_rows(dt, day, sims_by, props):
    """Double-double / triple-double probabilities and same-player / teammate joint over probabilities (sims) vs results."""
    act = {}
    for r in day.itertuples():
        act[norm(r.name)] = dict(pts=r.pts, reb=r.reb, ast=r.ast, tpm=r.tpm, stl=r.stl, blk=r.blk, pra=r.pts + r.reb + r.ast)
    main = {}   # (player) -> {stat: (line, p_cons)} line nearest a coin flip
    for pr in props:
        if pr["stat"] not in ("pts", "reb", "ast", "tpm"): continue
        k = norm(pr["player"]); cur = main.setdefault(k, {}).get(pr["stat"])
        if cur is None or abs(pr["p_cons"] - .5) < abs(cur[1] - .5): main[k][pr["stat"]] = (pr["line"], pr["p_cons"], pr["game"])
    out = []
    for (gm, tm_), S in sims_by.items():
        sim = S["sim"]; R = S["roster"]
        names = [norm(n) for n in R.name]
        tops = []
        for j, nm in enumerate(names):
            a = act.get(nm)
            if a is None: continue
            m = sim["_played"][:, j]
            if m.sum() < 200: continue
            X = {s: sim[s][m, j] for s in ("pts", "reb", "ast", "stl", "blk", "tpm")}
            n10 = sum((X[s] >= 10).astype(int) for s in ("pts", "reb", "ast", "stl", "blk"))
            a10 = sum(int(a[s] >= 10) for s in ("pts", "reb", "ast", "stl", "blk"))
            out.append(dict(kind="dd", date=dt, game=gm, team=tm_, player=nm, p=float((n10 >= 2).mean()), y=int(a10 >= 2),
                            p_td=float((n10 >= 3).mean()), y_td=int(a10 >= 3), exp_pts=float(X["pts"].mean())))
            L = main.get(nm, {})
            st = [s for s in ("pts", "reb", "ast", "tpm") if s in L]
            for i in range(len(st)):
                for k in range(i + 1, len(st)):
                    s1, s2 = st[i], st[k]; (l1, c1, _), (l2, c2, _) = L[s1], L[s2]
                    o1, o2 = X[s1] > l1, X[s2] > l2
                    if a[s1] == l1 or a[s2] == l2: continue
                    out.append(dict(kind="same", date=dt, game=gm, team=tm_, player=nm, pair=f"{s1}+{s2}", p=float((o1 & o2).mean()),
                                    p_ind=float(o1.mean() * o2.mean()), m1=float(o1.mean()), m2=float(o2.mean()), c1=c1, c2=c2,
                                    y=int(a[s1] > l1 and a[s2] > l2)))
            if "pts" in L and a["pts"] != L["pts"][0]: tops.append((L["pts"][0], nm, j, X["pts"] > L["pts"][0], a["pts"] > L["pts"][0], L["pts"][1], m))
        tops.sort(key=lambda t: -t[0])
        if len(tops) >= 2:
            (l1, n1, j1, _, y1, c1, _), (l2, n2, j2, _, y2, c2, _) = tops[:2]
            both = sim["_played"][:, j1] & sim["_played"][:, j2]
            o1 = sim["pts"][both, j1] > l1; o2 = sim["pts"][both, j2] > l2
            out.append(dict(kind="mates", date=dt, game=gm, team=tm_, player=n1 + "|" + n2, pair="pts+pts", p=float((o1 & o2).mean()),
                            p_ind=float(o1.mean() * o2.mean()), m1=float(o1.mean()), m2=float(o2.mean()), c1=c1, c2=c2, y=int(y1 and y2)))
    return out


# ------------------------------------------------------------------ backtest
def backtest(df, d_from, d_to, odds_path=None, sims=4000, market=None, anchor=None, tag="bt"):
    dates = sorted(x for x in df.date.unique() if d_from <= x <= d_to)
    dates = dates[::int(os.environ.get("BT_EVERY", "1"))]
    prows, grows = [], []
    global PROPROWS, JOINTROWS; PROPROWS = []; JOINTROWS = []
    global DDROWS; DDROWS = []
    for dt in dates:
        P, teams, lg = fit(df, dt)
        day = df[df.date == dt]
        act_by = {norm(n): dict(pts=r.pts, reb=r.reb, ast=r.ast, tpm=r.tpm, pra=r.pts + r.reb + r.ast, stl=r.stl, blk=r.blk)
                  for n, r in zip(day.name, day.itertuples())}
        ML = (market or {}).get("lines", {}).get(dt, {})
        slate = []
        for r in day.drop_duplicates("gid")[["away", "home"]].itertuples():
            m = ML.get((r.away, r.home))
            slate.append(dict(date=dt, away=r.away, home=r.home, spread_home=m["spread_home"] if m else "", total=m["total"] if m else "",
                              home_pts=m["home_pts"] if m else "", away_pts=m["away_pts"] if m else ""))
        # "injuries": players who did not appear in the box = out (perfect-information availability, so the test
        # isolates the rate / minutes model from the news problem)
        played = set(zip(day.name.map(norm), day.team))
        inj = {(norm(n), t): "Out" for n, t in zip(P.name, P.team) if (norm(n), t) not in played}
        if os.environ.get("AVAIL") == "last":   # pre-news availability: out = didn't play in the team's previous game
            inj = {}
            prev = df[(df.date < dt) & df.team.isin(set(day.team))]
            for tm_, h in prev.groupby("team"):
                pl = set(h[h.date == h.date.max()].name.map(norm))
                inj.update({(norm(n), t): "Out" for n, t in zip(P.name, P.team) if t == tm_ and norm(n) not in pl})
        if anchor is not None:
            pp, gg = project_anchored(P, teams, lg, slate, inj, sims=sims, seed=1, w=anchor)
        else:
            pp, gg = project(P, teams, lg, slate, inj, sims=sims, seed=1)
        # prop probabilities at every market line of the day (players who played)
        sims_by = {}
        for g in slate:
            for tm_, S in (g.get("_sims") or {}).items(): sims_by[(f"{team(g['away'])}@{team(g['home'])}", tm_)] = S
        for (gm, tm_), S in sims_by.items():
            sm = S["sim"]
            for j, nm in enumerate(S["roster"].name):
                a = act_by.get(norm(nm))
                if a is None: continue
                m = sm["_played"][:, j]
                if m.sum() < 50: continue
                ten = np.stack([sm[k][m, j] >= 10 for k in ("pts", "reb", "ast", "stl", "blk")], 1)
                cnt = ten.sum(1); mg = ten.mean(0)
                pi = mg[:3]; p_ind2 = pi[0]*pi[1] + pi[0]*pi[2] + pi[1]*pi[2] - 2*pi[0]*pi[1]*pi[2]
                ac = sum(int(a[k] >= 10) for k in ("pts", "reb", "ast", "stl", "blk"))
                DDROWS.append(dict(date=dt, game=gm, team=tm_, player=nm, p_dd=float((cnt >= 2).mean()), p_td=float((cnt >= 3).mean()),
                                   p_dd_ind=float(p_ind2), p10_pts=mg[0], p10_reb=mg[1], p10_ast=mg[2],
                                   m_pts=float(sm["pts"][m, j].mean()), m_reb=float(sm["reb"][m, j].mean()), m_ast=float(sm["ast"][m, j].mean()),
                                   dd=int(ac >= 2), td=int(ac >= 3), a_pts=a["pts"], a_reb=a["reb"], a_ast=a["ast"]))
        for pr in (market or {}).get("props_by_day", {}).get(dt, []):
            for (gm, tm_), S in sims_by.items():
                if gm != pr["game"]: continue
                p = prob_over(S, pr["player"], pr["stat"], pr["line"])
                if p is None: continue
                a = act_by.get(norm(pr["player"]))
                if a is None: continue
                PROPROWS.append(dict(pr, p_model=p, actual=a.get(pr["stat"]), team=tm_))
                break
        JOINTROWS.extend(joint_rows(dt, day, sims_by, (market or {}).get("props_by_day", {}).get(dt, [])))
        act = day.set_index([day.name, day.team])
        for r in pp.itertuples():
            key = (r.player, r.team)
            if key not in act.index: continue
            a = act.loc[key]
            if isinstance(a, pd.DataFrame): a = a.iloc[0]
            prows.append(dict(date=dt, player=r.player, team=r.team, exp_min=r.exp_min, act_min=a["min"],
                              **{f"{s}_proj": getattr(r, f"{s}_mean") for s in PROP_STATS},
                              **{f"{s}_act": a[s] for s in PROP_STATS}))
        res = day.drop_duplicates("gid").set_index(["away", "home"])
        for r in gg.itertuples():
            a = res.loc[(r.away, r.home)]
            grows.append(dict(date=dt, game=r.game, proj_margin=r.proj_margin_home, act_margin=a.home_score - a.away_score,
                              proj_total=r.proj_total, act_total=a.home_score + a.away_score, p_home=r.p_home_win,
                              home_won=int(a.home_score > a.away_score)))
        print(f"  {dt}: {len(slate)} games, {len(pp)} players")
    BP, BG = pd.DataFrame(prows), pd.DataFrame(grows)
    pd.DataFrame(JOINTROWS).to_csv(os.path.join(OUT, f"{tag}_joint.csv"), index=False)
    pd.DataFrame(PROPROWS).to_csv(os.path.join(OUT, f"{tag}_props.csv"), index=False)
    pd.DataFrame(DDROWS).to_csv(os.path.join(OUT, f"{tag}_dd.csv"), index=False)
    os.makedirs(OUT, exist_ok=True)
    BP.to_csv(os.path.join(OUT, f"{tag}_players.csv"), index=False); BG.to_csv(os.path.join(OUT, f"{tag}_games.csv"), index=False)
    print("\n== players (played only) ==")
    rot = BP[BP.act_min >= 15]
    print(f"minutes MAE {np.abs(rot.exp_min - rot.act_min).mean():.2f} (rotation players, n={len(rot)})")
    for s in PROP_STATS:
        e = rot[f"{s}_proj"] - rot[f"{s}_act"]
        print(f"{s:4s} MAE {np.abs(e).mean():5.2f}  bias {e.mean():+5.2f}  corr {np.corrcoef(rot[f'{s}_proj'], rot[f'{s}_act'])[0,1]:.3f}")
    print("\n== games ==")
    print(f"n={len(BG)} margin MAE {np.abs(BG.proj_margin - BG.act_margin).mean():.2f}  total MAE {np.abs(BG.proj_total - BG.act_total).mean():.2f}"
          f"  total bias {(BG.proj_total - BG.act_total).mean():+.2f}  side hit {((BG.p_home > .5) == (BG.home_won == 1)).mean():.3f}")
    if odds_path and os.path.exists(odds_path):
        compare_to_market(BG, BP, odds_path)
    return BP, BG


def compare_to_market(BG, BP, odds_path):
    """Against the odds archive: does the model's total / margin beat the closing-ish bookie line? Player props: hit rate of
    'model says over' at the archived main lines (board_props rows, one quote per player/stat/line/run)."""
    O = pd.read_csv(odds_path, dtype=str).fillna("")
    O = O[O.source.isin(["board_props", "board_chances", "raw_snapshot"])]
    O["line_f"] = pd.to_numeric(O.line, errors="coerce"); O["odds_f"] = pd.to_numeric(O.odds, errors="coerce")
    # ---- games: latest total per slate (US date = slate_date - 1 day roughly; match on teams instead)
    print("\n== vs market ==")
    tot = O[(O.market == "Total") & O.player.eq("")].copy()
    if len(tot):
        tot["us_date"] = (pd.to_datetime(tot.slate_date) - pd.Timedelta(days=1)).dt.strftime("%Y%m%d")
        tot = tot.sort_values("run_time_aedt").groupby(["us_date", "game"]).last().reset_index()
        print(f"(market totals available for {len(tot)} game-days; join by team names is left for the review step)")
    # ---- props: model projection vs archived line
    pr = O[(O.source == "board_props") & (O.market.isin(["Points", "Rebounds", "Assists", "PRA", "Threes"]))].copy()
    pr["us_date"] = (pd.to_datetime(pr.slate_date) - pd.Timedelta(days=1)).dt.strftime("%Y%m%d")
    pr = pr.sort_values("run_time_aedt").groupby(["us_date", "player", "market", "line_f"]).last().reset_index()
    m = {"Points": "pts", "Rebounds": "reb", "Assists": "ast", "PRA": "pra", "Threes": "tpm"}
    BP2 = BP.copy(); BP2["key"] = BP2.player.map(norm)
    pr["key"] = pr.player.map(norm)
    j = pr.merge(BP2, left_on=["us_date", "key"], right_on=["date", "key"], suffixes=("", "_m"))
    if not len(j):
        print("no prop lines matched the backtest window"); return
    rows = []
    for mk, s in m.items():
        x = j[j.market == mk]
        if not len(x): continue
        model_over = x[f"{s}_proj"] > x.line_f
        act_over = x[f"{s}_act"] > x.line_f
        push = x[f"{s}_act"] == x.line_f
        agree = (model_over == act_over) & ~push
        # only count where the model is at least 1 unit (or 0.5 for threes) away from the line
        gap = (x[f"{s}_proj"] - x.line_f).abs()
        firm = gap >= (0.5 if s == "tpm" else 1.5)
        rows.append(dict(market=mk, lines=len(x), model_side_hit=f"{agree.mean()*100:.1f}%",
                         firm_lines=int(firm.sum()), firm_hit=f"{agree[firm].mean()*100:.1f}%" if firm.sum() else "-",
                         proj_vs_line_bias=f"{(x[f'{s}_proj'] - x.line_f).mean():+.2f}"))
    print(pd.DataFrame(rows).to_string(index=False))
    print("(52.4% is break-even at 1.91; the firm-lines column is the one that matters)")


# ------------------------------------------------------------------ cli
def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build"); b.add_argument("paths", nargs="+")
    p = sub.add_parser("project"); p.add_argument("--date", required=True); p.add_argument("--slate", required=True)
    p.add_argument("--injuries"); p.add_argument("--rotowire"); p.add_argument("--sims", type=int, default=20000)
    t = sub.add_parser("backtest"); t.add_argument("--from", dest="d_from", required=True); t.add_argument("--to", dest="d_to", required=True)
    t.add_argument("--odds"); t.add_argument("--sims", type=int, default=4000)
    t.add_argument("--market"); t.add_argument("--anchor", type=float); t.add_argument("--tag", default="bt")
    a = ap.parse_args()
    if a.cmd == "build":
        build(sorted(sum((glob.glob(x) for x in a.paths), [])))
    elif a.cmd == "project":
        df = load_boxes()
        us = a.date.replace("-", "")
        P, teams, lg = fit(df, us)
        slate = list(csv.DictReader(open(a.slate)))
        for s in slate: s.setdefault("date", a.date)
        inj = {}
        if a.injuries:
            for r in csv.DictReader(open(a.injuries)):
                inj[(norm(r["player"]), team(r["team"]))] = r["status"]
        pp, gg = project(P, teams, lg, slate, inj, sims=a.sims, rotowire=load_rotowire(a.rotowire))
        os.makedirs(OUT, exist_ok=True)
        pp.to_csv(os.path.join(OUT, f"{a.date}_players.csv"), index=False); gg.to_csv(os.path.join(OUT, f"{a.date}_games.csv"), index=False)
        print(gg.to_string(index=False)); print(f"\n{len(pp)} player projections -> out/{a.date}_players.csv")
    elif a.cmd == "backtest":
        mk = None
        if a.market:
            import markets
            pr = markets.props(a.market); byd = {}
            for r in pr: byd.setdefault(r["date_us"], []).append(r)
            mk = dict(lines=markets.market_lines(a.market), props_by_day=byd)
        backtest(load_boxes(), a.d_from.replace("-", ""), a.d_to.replace("-", ""), a.odds, a.sims, market=mk, anchor=a.anchor, tag=a.tag)


if __name__ == "__main__":
    main()
