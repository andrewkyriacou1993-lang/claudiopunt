#!/usr/bin/env python3
"""Odds API snapshot files (oapih_<D>_morning.txt / _close.txt, D = AEDT date) -> game lines and prop prices.
Game: sp line = HOME spread, a = away price, b = home price; tot a = over, b = under.
market_lines(): {US date YYYYMMDD: {(away, home): dict(spread_home, total, home_pts, away_pts, src)}}
  Pinnacle when it has both markets, else the median line across books. The line is moved by the no-vig price skew
  (p - 0.5) * SD * sqrt(2*pi) with SD 13.5 (margin) / 18.5 (total), so -3.5 at 1.80 / 2.05 counts as about -3.8.
props(): rows date_us, game, player, stat, line, p_pin (Pinnacle no-vig over), p_cons (median no-vig over across books),
  best_over / best_under at Andrew's AU books, n_books."""
import glob, os, re, math, statistics
from datetime import date, timedelta
AU = {"sportsbet", "pointsbetau", "ladbrokes_au", "neds", "tab", "betr_au", "dabble_au", "betright", "unibet", "playup"}
SDM, SDT = 13.5, 18.5
STATMAP = {"Points": "pts", "Rebounds": "reb", "Assists": "ast", "Threes": "tpm", "PRA": "pra", "Pts+Reb+Ast": "pra",
           "Steals": "stl", "Blocks": "blk"}


def _us(d_aedt):
    y, m, d = map(int, d_aedt.split("-"))
    return (date(y, m, d) - timedelta(days=1)).strftime("%Y%m%d")


def _blocks(path):
    B, cur = {}, None
    for ln in open(path, encoding="utf-8"):
        ln = ln.rstrip("\n")
        if ln.startswith("###"): cur = ln[3:]; B[cur] = []; continue
        if cur and ln: B[cur].append(ln.split("|"))
    return B


def _nv(a, b):
    try:
        a, b = float(a), float(b)
        if a <= 1 or b <= 1: return None
        pa, pb = 1 / a, 1 / b
        return pa / (pa + pb)
    except (TypeError, ValueError):
        return None


def files(folder, kind="morning"):
    out = {}
    for f in glob.glob(os.path.join(folder, f"oapih_*_{kind}.txt")):
        m = re.search(r"oapih_(\d{4}-\d{2}-\d{2})_", f)
        if m: out[_us(m.group(1))] = f
    return out


def market_lines(folder, kind="morning"):
    res = {}
    for us, f in files(folder, kind).items():
        G = _blocks(f).get("OAPI_GAMES", [])[1:]
        by = {}
        for r in G:
            if len(r) < 6: continue
            bk, g, mkt, line, a, b = r[:6]
            if mkt in ("sp", "tot") and line not in ("",):
                by.setdefault(g, {}).setdefault(mkt, []).append((bk, float(line), _nv(a, b)))
        day = {}
        for g, M in by.items():
            if "sp" not in M or "tot" not in M or "@" not in g: continue
            def pick(lst):
                pin = [x for x in lst if x[0] == "pinnacle" and x[2] is not None]
                if pin: return pin[0][1], pin[0][2], "pinnacle"
                ok = [x for x in lst if x[2] is not None]
                med = statistics.median(x[1] for x in ok)
                near = [x[2] for x in ok if x[1] == med] or [0.5]
                return med, statistics.mean(near), "median"
            sl, sp_p_away, s1 = pick(M["sp"]); tl, p_over, s2 = pick(M["tot"])
            k = math.sqrt(2 * math.pi)
            # sp: a = away covers (away +(-line)); home covers prob = 1 - p_away
            p_home = 1 - sp_p_away
            margin_home = -sl + (p_home - 0.5) * SDM * k
            total = tl + (p_over - 0.5) * SDT * k
            a, h = g.split("@")
            day[(a, h)] = dict(spread_home=sl, total=tl, margin_home=margin_home, total_adj=total,
                               home_pts=(total + margin_home) / 2, away_pts=(total - margin_home) / 2, src=s1 + "/" + s2)
        res[us] = day
    return res


def props(folder, kind="morning"):
    rows = []
    for us, f in files(folder, kind).items():
        P = _blocks(f).get("OAPI_PROPS", [])[1:]
        by = {}
        for r in P:
            if len(r) < 7: continue
            bk, g, pl, st, line, o, u = r[:7]
            s = STATMAP.get(st)
            if not s: continue
            try: line = float(line)
            except ValueError: continue
            by.setdefault((g, pl, s, line), []).append((bk, o, u))
        for (g, pl, s, line), L in by.items():
            nvs = [(bk, _nv(o, u)) for bk, o, u in L]
            pin = [p for bk, p in nvs if bk == "pinnacle" and p is not None]
            allp = [p for bk, p in nvs if p is not None]
            if not allp: continue
            au = [(bk, float(o), float(u)) for bk, o, u in L if bk in AU and o and u]
            rows.append(dict(date_us=us, game=g, player=pl, stat=s, line=line, p_pin=pin[0] if pin else None,
                             p_cons=statistics.median(allp), n_books=len(allp),
                             best_over=max((x[1] for x in au), default=None), best_under=max((x[2] for x in au), default=None),
                             bk_over=max(au, key=lambda x: x[1])[0] if au else None, bk_under=max(au, key=lambda x: x[2])[0] if au else None))
    return rows


if __name__ == "__main__":
    import sys
    ML = market_lines(sys.argv[1]); PR = props(sys.argv[1])
    print(len(ML), "days,", sum(len(v) for v in ML.values()), "games,", len(PR), "prop lines,",
          sum(1 for r in PR if r["p_pin"] is not None), "with Pinnacle")
    d = sorted(ML)[0]; print(d, list(ML[d].items())[:2])
