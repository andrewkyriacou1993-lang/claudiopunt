#!/usr/bin/env python3
"""
Maintain the track record: add today's picks, settle earlier ones.

  python grade.py --history board/history.csv --today board/today_picks.csv [--results raw/results_2026-10-27.txt ...]

history.csv : every logged pick (carried over from the board each day)
results     : output of collect_results.js for the date it was run with (###FINALS, ###BOX)
Settles: ml / spread / total from final scores; props from box scores (DNP = void);
multi = all legs won (void legs drop out of the odds). Profit is in % of bankroll.
"""
import argparse, math, csv, os, re, unicodedata
from nba_teams import ABBR, to_full, short

COLS = ["date", "posted", "id", "category", "game", "pick", "kind", "team", "player", "stat", "side", "line", "odds",
        "book", "prob", "ev_pct", "stake_u", "legs", "result", "profit_u", "running_u",
        "close_src", "close_line", "close_prob", "clv_pct", "best",
        "mkt_prob", "raw_prob", "bet_type", "trigger", "close_odds", "close_min",
        "ctx"]   # 7 Nov 2026: stacker context (stack_ctx.py); blank for every other row


def norm(name):
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower().replace(".", "").replace("'", "")
    for suf in (" jr", " iii", " ii", " iv"):
        if s.endswith(suf):
            s = s[: -len(suf)]
    return s.strip()


def blocks(path):
    out, cur = {}, None
    for line in open(path, encoding="utf-8").read().splitlines():
        line = line.strip().strip('"')
        if line.startswith("###"):
            cur = line[3:].strip(); out[cur] = []
        elif cur and line:
            out[cur].append(line)
    return out


def load_results(paths):
    finals, box = {}, {}
    for path in paths:
        date = re.search(r"(\d{4}-\d{2}-\d{2})", os.path.basename(path)).group(1)
        b = blocks(path)
        for r in csv.DictReader(b.get("FINALS", []), delimiter="|"):
            key = (date, f"{short(to_full(r['away']))} @ {short(to_full(r['home']))}")
            finals[key] = r
        for r in csv.DictReader(b.get("BOX", []), delimiter="|"):
            box[(date, norm(r["player"]))] = r
        for r in csv.DictReader(b.get("FIRST", []), delimiter="|"):     # first score of each game (any points)
            key = (date, f"{short(to_full(r['away']))} @ {short(to_full(r['home']))}")
            if key in finals:
                finals[key]["first"] = r["first_scorer"]
    return finals, box


def settle(p, finals, box):
    """Return 'win' / 'loss' / 'push' / 'void' / 'pending'."""
    d = p["date"]
    if p["kind"] in ("ml", "spread", "total"):
        f = finals.get((d, p["game"]))
        if not f or f["status"] != "final":
            return "pending"
        ap, hp = float(f["away_pts"]), float(f["home_pts"])
        home_full, away_full = to_full(f["home"]), to_full(f["away"])
        if p["kind"] == "total":
            tot, line = ap + hp, float(p["line"])
            if tot == line:
                return "push"
            return "win" if (tot > line) == (p["side"] == "Over") else "loss"
        is_home = to_full(p["team"]) == home_full
        margin = (hp - ap) if is_home else (ap - hp)
        if p["kind"] == "ml":
            return "win" if margin > 0 else "loss"
        adj = margin + float(p["line"])
        return "push" if adj == 0 else ("win" if adj > 0 else "loss")
    if p["kind"] == "team_total":         # 8 Nov 2026: one team's points over / under (team_totals.py)
        f = finals.get((d, p["game"]))
        if not f or f["status"] != "final":
            return "pending"
        pts = float(f["home_pts"]) if to_full(p["team"]) == to_full(f["home"]) else float(f["away_pts"])
        line = float(p["line"])
        if pts == line:
            return "push"
        return "win" if (pts > line) == (p["side"] == "Over") else "loss"
    if p["kind"] == "prop":
        r = box.get((d, norm(p["player"])))
        if r is None:
            # player not in a finished box score yet
            f = finals.get((d, p["game"]))
            return "void" if f and f["status"] == "final" else "pending"
        if r["min"] in ("DNP", "", "0"):
            return "void"
        if p["stat"] in ("Steals", "Blocks") and not r.get({"Steals": "stl", "Blocks": "blk"}[p["stat"]]):
            return "pending"                     # results file without steals/blocks columns (older collector)
        val = {"Points": lambda: float(r["pts"]), "Rebounds": lambda: float(r["reb"]), "Assists": lambda: float(r["ast"]),
               "PRA": lambda: float(r["pts"]) + float(r["reb"]) + float(r["ast"]), "Threes": lambda: float(r["tpm"]),
               "Steals": lambda: float(r["stl"]), "Blocks": lambda: float(r["blk"]),
               # 8 Nov 2026: two-stat lines from RotoWire ProBets (probets.py)
               "P+A": lambda: float(r["pts"]) + float(r["ast"]), "P+R": lambda: float(r["pts"]) + float(r["reb"]),
               "R+A": lambda: float(r["reb"]) + float(r["ast"])}[p["stat"]]()
        line = float(p["line"])
        return "win" if (val > line) == (p["side"] == "Over") else "loss"
    if p["kind"] == "fb":
        f = finals.get((d, p["game"]))
        if not f or f["status"] != "final" or not f.get("first"):
            return "pending"
        r = box.get((d, norm(p["player"])))
        if r is None or r["min"] in ("DNP", "", "0"):
            return "void"
        return "win" if norm(f["first"]) == norm(p["player"]) else "loss"
    if p["kind"] == "combo":            # one player clearing every threshold, e.g. stat "P15+R4+A4" (15+ pts, 4+ reb, 4+ ast)
        r = box.get((d, norm(p["player"])))
        if r is None:
            f = finals.get((d, p["game"]))
            return "void" if f and f["status"] == "final" else "pending"
        if r["min"] in ("DNP", "", "0"):
            return "void"
        col = {"P": "pts", "R": "reb", "A": "ast", "T": "tpm"}
        if any(k[0] == "T" for k in p["stat"].split("+")) and not r.get("tpm"):
            return "pending"            # an old results file without made threes
        ok = all(float(r[col[k[0]]] or 0) >= float(k[1:]) for k in p["stat"].split("+"))
        return "win" if ok else "loss"
    return "pending"


def profit(result, odds, stake):
    if result == "win":
        return round(stake * (odds - 1), 3)
    if result == "loss":
        return round(-stake, 3)
    if result in ("push", "void"):
        return 0.0
    return ""


GAME_CAP, ALT_GAME_CAP = 6.0, 1.5
# Daily cap (29 Oct 2026, Andrew): until bets beat the close, at most DAY_CAP units staked per day across all runs.
# The evening card fills it first (it runs first); later runs take what is left, best EV first.
DAY_CAP = 20.0        # 9 Nov 2026 (Andrew: "let's do a 20 units per day cap"); was cut to 10u on 8 Nov evening
LONGSHOT_CAP = 1.0     # 7 Nov 2026 (Andrew): threes share at most 1u staked PER GAME (was 3u per day, 6 Nov),
                       # so early games no longer use up the late games' long-shot room
LONGSHOT_CATS = ("Threes",)   # 7 Nov 2026 (Andrew): stackers have no limit (a minimum boost instead, combo_price.py)
UNCAPPED = ("Top stack", "Stacker", "Sharp", "RotoWire", "RW minutes", "Sharp price", "PRA 34+ Unders")  # 23 Nov 2026: + RW minutes, Sharp price  # 8 Nov 2026: Sharp (ProBets) bets at a flat 1u, no caps  # 6 Nov 2026 (Andrew: "no staking limit for top stacks"): no long-shot, per-game or daily cap,
                           # and they don't use up any cap; still one per player per day (top_stack.py)
EVENING_CAP = 14.0     # half the day cap (9 Nov 2026); the evening card may use up to this much, leaving the rest for the morning / late games


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--history", default="board/history.csv")
    ap.add_argument("--today", default="board/today_picks.csv")
    ap.add_argument("--backfill", default="")
    ap.add_argument("--results", nargs="*", default=[])
    a = ap.parse_args()
    hist = list(csv.DictReader(open(a.history))) if os.path.exists(a.history) else []
    # Every recommended pick is locked at the odds and stake it was first given:
    # later runs only ADD picks not seen before; they never change or remove one.
    seen = {h["id"] for h in hist}
    byid0 = {h["id"]: h for h in hist}
    # Exposure rules (28 Oct 2026, Andrew):
    #  1. one bet per player per stat per day: a later run (top-up / lineup watch) never adds another line or rung on a
    #     player-stat already in today's ledger;
    #  2. at most GAME_CAP units staked on any one game per day (singles, alt lines, first basket; multis are not
    #     counted), and within that at most ALT_GAME_CAP units on long-odds alternate lines. Each run's picks are taken
    #     best EV first; the pick that reaches a cap is cut down to what is left (under 0.1u is dropped).
    def pkey(t):
        if t.get("kind") == "prop" and t.get("player"):
            return (t["date"], t.get("player", ""), t.get("stat", ""))
        # one bet per game market per day (moneyline / line / total), so an opening-price bet is not doubled later at
        # another number
        if t.get("kind") in ("ml", "spread", "total") and t.get("game"):
            return (t["date"], t["game"], t["kind"])
        if t.get("kind") == "team_total" and t.get("game"):
            return (t["date"], t["game"], "tt:" + t.get("team", ""))
        return None
    MULTI = ("Multi", "Multi leg", "80% multi")
    # 0u rows (tracking-only longshots, multi legs) never block a real bet and never use up a cap
    taken = {pkey(h) for h in hist if pkey(h) and h.get("category") not in MULTI and float(h.get("stake_u") or 0) > 0}
    used, alt_used, day_used, eve_used, ls_used = {}, {}, {}, {}, {}
    for h in hist:
        if h.get("category") in MULTI or h.get("category") in UNCAPPED:
            continue
        if h.get("category") in LONGSHOT_CATS:
            lk = (h["date"], h.get("game", ""))
            ls_used[lk] = ls_used.get(lk, 0.0) + float(h.get("stake_u") or 0)
        day_used[h["date"]] = day_used.get(h["date"], 0.0) + float(h.get("stake_u") or 0)
        if h.get("trigger") in ("evening", "opening"):
            eve_used[h["date"]] = eve_used.get(h["date"], 0.0) + float(h.get("stake_u") or 0)
        g = (h["date"], h.get("game", ""))
        used[g] = used.get(g, 0.0) + float(h.get("stake_u") or 0)
        if h.get("category") == "Alt line":
            alt_used[g] = alt_used.get(g, 0.0) + float(h.get("stake_u") or 0)
    skipped = []
    # 8 Nov 2026 (Andrew): no bet on a player RotoWire projects at 0 minutes (newest raw/rwproj_<date>_*.txt of the pick's
    # date, collect_rwproj.js). Without a RotoWire file for that date nothing is blocked.
    rw_out_cache = {}

    def rw_out(date):
        if date not in rw_out_cache:
            import glob
            fs = sorted(glob.glob(f"raw/rwproj_{date}_*.txt"))
            outs = set()
            if fs:
                b = blocks(fs[-1])
                for r in csv.DictReader(b.get(next((k for k in b if k.startswith("RWPROJ") and "ERROR" not in k), "x"), []), delimiter="|"):
                    try:
                        if float(r.get("min") or 0) == 0:
                            outs.add(norm(r["player"]))
                    except ValueError:
                        pass
            rw_out_cache[date] = outs
        return rw_out_cache[date]
    # tip times of the board's slate (board/games.csv tip_aedt, date from board/meta.csv)
    tips = {}
    try:
        # games.csv is rewritten by export_board.py before grade.py runs, but meta.csv only after it, so the scripts pass
        # the board's date in BOARD_DATE; meta.csv is the fallback for direct calls
        mdate = os.environ.get("BOARD_DATE") or next(csv.DictReader(open("board/meta.csv")))["date"]
        for g in csv.DictReader(open("board/games.csv")):
            if g.get("tip_aedt"):
                tips[(mdate, g["game"])] = f"{mdate} {g['tip_aedt']}"
        # 1 Dec 2026: Sportsbet drops a game from its page once it is well under way, so games.csv loses it and the guard
        # used to fail OPEN (3 "Sharp price" picks logged on Wizards @ Hornets 2h15 after its tip). Every Sportsbet snapshot
        # of the day (this session's raw/sb_<D>_*.txt and raw/closes/ restored from the site repo) carries ###GAMES with
        # the tip, so the day's full slate is rebuilt from them; a game seen in no slate source at all is treated as started.
        try:
            import glob as _gl
            from nba_teams import short as _short
            for sf in _gl.glob(f"raw/sb_{mdate}_*.txt") + _gl.glob(f"raw/closes/sb_{mdate}_*.txt"):
                blk = False
                for ln in open(sf, encoding="utf-8"):
                    ln = ln.rstrip("\n")
                    if ln.startswith("###"):
                        blk = ln.startswith("###GAMES"); continue
                    if not blk or ln.startswith("date,"):
                        continue
                    f = ln.split(",")
                    if len(f) >= 4 and f[0] == mdate and f[1]:
                        tips.setdefault((mdate, f"{_short(f[2])} @ {_short(f[3])}"), f"{mdate} {f[1]}")
        except Exception:
            pass
    except (OSError, StopIteration, KeyError):
        mdate = ""
    import datetime as _dt, zoneinfo as _zi
    now_aedt = _dt.datetime.now(_zi.ZoneInfo("Australia/Sydney")).strftime("%Y-%m-%d %H:%M")

    def game_started(t):
        tip = tips.get((t.get("date", ""), t.get("game", "")))
        if not tip and tips and mdate and t.get("date") == mdate and t.get("game"):
            return True   # fail closed: a game of the board's date in no slate source has started (or is off the board)
        return bool(tip) and (t.get("posted") or now_aedt) >= tip

    for path in (a.backfill, a.today):
        if path and os.path.exists(path):
            today_rows = list(csv.DictReader(open(path)))
            today_rows.sort(key=lambda t: (t.get("category") in MULTI, -float(t.get("ev_pct") or 0)))
            leg_ids = {l for t in today_rows for l in (t.get("legs") or "").split(";") if l}

            def keep_for_multi(t, why):
                # a pick a multi needs for settling is still logged, at 0u, so the multi can be graded
                if t["id"] in leg_ids:
                    t["stake_u"] = 0
                    hist.append(t); seen.add(t["id"]); byid0[t["id"]] = t
                    skipped.append(f"{t['pick']} ({why}; logged at 0u as a multi leg)")
                else:
                    skipped.append(f"{t['pick']} ({why})")
            today_rows = [t for t in today_rows if t.get("category") != "First basket"]   # first basket paused 2026-11-03
            for t in today_rows:
                if t["id"] not in seen:
                    # 9 Nov 2026: never log a NEW pick (staked or 0u) on a game that had tipped when it was posted. Central
                    # guard for every step that logs through here (team_totals, rw_bets, probets, combos ...); on 9 Nov
                    # 22 picks were logged on 76ers @ Bulls 45-60 min after its 7:40 tip. Backfills are exempt.
                    if path != a.backfill and game_started(t):
                        skipped.append(f"{t['pick']} ({t.get('game')} had already started at {t.get('posted') or 'now'})")
                        continue
                    if t.get("player") and float(t.get("stake_u") or 0) > 0 and norm(t["player"]) in rw_out(t["date"]):
                        keep_for_multi(t, f"RotoWire projects {t['player']} at 0 minutes"); continue
                    if t.get("category") not in MULTI:
                        k = pkey(t)
                        if float(t.get("stake_u") or 0) <= 0:          # tracking-only (0u): logged for CLV, no caps
                            hist.append(t); seen.add(t["id"]); byid0[t["id"]] = t
                            continue
                        if k and k in taken:
                            keep_for_multi(t, f"already a bet on {t.get('player') or t.get('game')} {t.get('stat') or t.get('kind')} today"); continue
                        t["_raw_stake"] = t.get("stake_u")
                        if t.get("category") in UNCAPPED:   # top stacks: no caps (stake still in 0.1u steps)
                            t["stake_u"] = round(max(0.1, math.floor(float(t.get("stake_u") or 0) * 10 + 0.5 + 1e-9) / 10), 1)
                            if t.get("category") == "Stacker":   # 7 Nov 2026 (Andrew): stacker filter bets at 0.15u - 0.05u steps here
                                t["stake_u"] = round(max(0.05, math.floor(float(t.get("_raw_stake") or t["stake_u"]) * 20 + 0.5 + 1e-9) / 20), 2)
                            if k:
                                taken.add(k)
                            hist.append(t); seen.add(t["id"]); byid0[t["id"]] = t
                            continue
                        g = (t["date"], t.get("game", ""))
                        left = GAME_CAP - used.get(g, 0.0)
                        if t.get("category") == "Alt line":
                            left = min(left, ALT_GAME_CAP - alt_used.get(g, 0.0))
                        lk = (t["date"], t.get("game", ""))
                        ls_cut = t.get("category") in LONGSHOT_CATS and LONGSHOT_CAP - ls_used.get(lk, 0.0) < left
                        if t.get("category") in LONGSHOT_CATS:
                            left = min(left, LONGSHOT_CAP - ls_used.get(lk, 0.0))
                        day_left = DAY_CAP - day_used.get(t["date"], 0.0)
                        if t.get("trigger") in ("evening", "opening"):
                            day_left = min(day_left, EVENING_CAP - eve_used.get(t["date"], 0.0))
                        # stakes in 0.1u steps (5 Nov 2026, Andrew): the stake rounds to the nearest 0.1u (half up), a cap cuts down
                        # to the 0.1u step below it
                        st = min(math.floor(float(t.get("stake_u") or 0) * 10 + 0.5 + 1e-9) / 10,
                                 math.floor(left * 10 + 1e-9) / 10, math.floor(day_left * 10 + 1e-9) / 10)
                        if st < 0.1 and float(t.get("stake_u") or 0) < 0.05:
                            keep_for_multi(t, "stake under 0.1u"); continue
                        if st < 0.1 and ls_cut and day_left >= 0.1:
                            keep_for_multi(t, f"{t.get('game')}: long-shot limit of {LONGSHOT_CAP:g}u a game reached"); continue
                        if st < 0.1:
                            keep_for_multi(t, f"{t.get('game')}: per-game limit reached" if day_left >= 0.1 else (f"evening card limit of {EVENING_CAP:g}u reached" if t.get("trigger") in ("evening", "opening") and DAY_CAP - day_used.get(t["date"], 0.0) >= 0.1 else f"daily limit of {DAY_CAP:g}u reached")); continue
                        t["stake_u"] = round(st, 1)
                        used[g] = used.get(g, 0.0) + st
                        day_used[t["date"]] = day_used.get(t["date"], 0.0) + st
                        if t.get("trigger") in ("evening", "opening"):
                            eve_used[t["date"]] = eve_used.get(t["date"], 0.0) + st
                        if t.get("category") == "Alt line":
                            alt_used[g] = alt_used.get(g, 0.0) + st
                        if t.get("category") in LONGSHOT_CATS:
                            ls_used[lk] = ls_used.get(lk, 0.0) + st
                        if k:
                            taken.add(k)
                    hist.append(t); seen.add(t["id"]); byid0[t["id"]] = t
                elif t.get("best") in ("1", "value") and byid0[t["id"]].get("best") != "1":
                    byid0[t["id"]]["best"] = t["best"]   # a pick that later made the card (best bet or value bet): flag it (odds and stake stay locked)
    for x in skipped:
        print("not logged:", x)
    finals, box = load_results(a.results)
    byid = {h["id"]: h for h in hist}
    for h in hist:
        if h["result"] != "pending" or h["kind"] == "multi":
            continue
        h["result"] = settle(h, finals, box)
        h["profit_u"] = profit(h["result"], float(h["odds"]), float(h["stake_u"] or 0))
    for h in hist:
        if h["kind"] != "multi" or h["result"] != "pending":
            continue
        legs = [byid.get(i) for i in h["legs"].split(";") if i]
        res = [l["result"] if l else "void" for l in legs]
        if "loss" in res:
            h["result"] = "loss"
        elif "pending" in res:
            continue
        else:
            live = [l for l, r in zip(legs, res) if r == "win"]
            if not live:
                h["result"] = "void"
            else:
                # the multi keeps its own locked odds; a void leg (player DNP) drops out at that leg's odds
                odds = float(h["odds"])
                for l, r in zip(legs, res):
                    if r in ("void", "push") and l:
                        odds /= float(l["odds"])
                h["odds"] = round(odds, 2)
                h["result"] = "win"
        h["profit_u"] = profit(h["result"], float(h["odds"]), float(h["stake_u"] or 0))
    # order of record: slate date, then when the pick was first posted, then pick
    hist.sort(key=lambda h: (h["date"], h.get("posted", ""), h["category"], h["pick"]))
    run = 0.0
    for h in hist:
        if h["result"] in ("win", "loss", "push", "void"):
            run += float(h["profit_u"] or 0)
            h["running_u"] = round(run, 3)
        else:
            h["running_u"] = ""
    with open(a.history, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS); w.writeheader()
        for h in hist:
            w.writerow({k: h.get(k, "") for k in COLS})
    # legs of the 80% multi are logged at 0u so they can be graded; they are not bets of their own
    settled = [h for h in hist if h["result"] in ("win", "loss", "push", "void") and h["category"] != "Multi leg"
               and float(h.get("stake_u") or 0) > 0]
    pl = sum(float(h["profit_u"]) for h in settled if h["profit_u"] != "")
    staked = sum(float(h["stake_u"]) for h in settled if h["result"] in ("win", "loss"))
    w_ = sum(h["result"] == "win" for h in settled); l_ = sum(h["result"] == "loss" for h in settled)
    print(f"history: {len(hist)} picks, {len(settled)} settled ({w_}W-{l_}L), "
          f"P/L {pl:+.2f}u, ROI {pl / staked * 100 if staked else 0:+.1f}%; "
          f"{sum(h['result']=='pending' for h in hist)} pending")


if __name__ == "__main__":
    main()
