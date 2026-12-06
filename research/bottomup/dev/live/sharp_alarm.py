#!/usr/bin/env python3
"""Sharp-move alarm (6 Dec 2026): compare two Odds API files of the same slate and flag games where Pinnacle moved enough
to suggest news (an injury, a rest call, a lineup) - often before it is official. Read-only; no bets.

  python3 sharp_alarm.py <older oapi file> <newer oapi file> [--prop-pp 5] [--spread 1.0] [--total 2.0]

Output lines:
  ALARM|<game>|<what moved>         one per game with a big move (props: no-vig over chance on the same line moved >= prop-pp
                                    points, or the line itself moved >= 1.5; spread moved >= 1.0; total moved >= 2.0)
  GAMES|<codes comma-joined>        the games to re-check now (empty when nothing moved)
Games that had tipped at the newer snapshot are ignored (in-play prices)."""
import argparse, re


def blocks(path):
    B, cur = {}, None
    for ln in open(path, encoding="utf-8", errors="replace"):
        ln = ln.rstrip("\n")
        if ln.startswith("###"): cur = ln[3:]; B[cur] = []; continue
        if cur and ln: B[cur].append(ln.split("|"))
    return B


def nv(o, u):
    try:
        o, u = float(o), float(u)
        return (1 / o) / (1 / o + 1 / u) if o > 1 and u > 1 else None
    except ValueError:
        return None


def pin(path):
    B = blocks(path)
    meta = {r[0]: r[1] for r in B.get("OAPI_META", []) if len(r) >= 2}
    tips = {r[0]: r[1] for r in B.get("OAPI_EVENTS", [])[1:] if len(r) >= 2}
    snap = meta.get("snapshot_ts", "")
    games, props = {}, {}
    for r in B.get("OAPI_GAMES", [])[1:]:
        if len(r) >= 6 and r[0] == "pinnacle" and r[2] in ("sp", "tot") and r[3]:
            games[(r[1], r[2])] = float(r[3])
    for r in B.get("OAPI_PROPS", [])[1:]:
        if len(r) >= 7 and r[0] == "pinnacle":
            try: props.setdefault((r[1], r[2], r[3]), {})[float(r[4])] = nv(r[5], r[6])
            except ValueError: pass
    return snap, tips, games, props


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("old"); ap.add_argument("new")
    ap.add_argument("--prop-pp", type=float, default=5.0); ap.add_argument("--spread", type=float, default=1.0); ap.add_argument("--total", type=float, default=2.0)
    a = ap.parse_args()
    _, _, g0, p0 = pin(a.old)
    snap, tips, g1, p1 = pin(a.new)
    live = lambda g: not (snap and tips.get(g) and tips[g] <= snap)
    hits = {}
    for (g, m), v in g1.items():
        if not live(g) or (g, m) not in g0: continue
        d = v - g0[(g, m)]
        if (m == "sp" and abs(d) >= a.spread) or (m == "tot" and abs(d) >= a.total):
            hits.setdefault(g, []).append(f"{'spread' if m == 'sp' else 'total'} {g0[(g, m)]:+g} -> {v:+g}" if m == "sp" else f"total {g0[(g, m)]:g} -> {v:g}")
    for (g, pl, st), L1 in p1.items():
        if not live(g) or (g, pl, st) not in p0: continue
        L0 = p0[(g, pl, st)]
        common = [x for x in L1 if x in L0 and L1[x] is not None and L0[x] is not None]
        moved = [(x, L0[x], L1[x]) for x in common if abs(L1[x] - L0[x]) * 100 >= a.prop_pp]
        main0 = min(L0, key=lambda x: abs((L0[x] or 0) - 0.5)) if L0 else None
        main1 = min(L1, key=lambda x: abs((L1[x] or 0) - 0.5)) if L1 else None
        if moved:
            x, o, n = max(moved, key=lambda t: abs(t[2] - t[1]))
            hits.setdefault(g, []).append(f"{pl} {st} {x:g}: over {o*100:.0f}% -> {n*100:.0f}%")
        elif main0 is not None and main1 is not None and abs(main1 - main0) >= 1.5:
            hits.setdefault(g, []).append(f"{pl} {st} line {main0:g} -> {main1:g}")
    for g, L in hits.items():
        print(f"ALARM|{g}|" + "; ".join(L[:6]) + (f" (+{len(L) - 6} more)" if len(L) > 6 else ""))
    print("GAMES|" + ",".join(sorted(hits)))


if __name__ == "__main__":
    main()
