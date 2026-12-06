# Fair-odds page (6 Dec 2026)

**What it is:** a private Claude page, https://claude.ai/artifact/HJdtPy7Tg33yCTkFzXtQuD (slug 84089833-c454-44fd-a4c9-24e4bbf1cb88). It shows `data/fairodds.csv`.
- That file is written by `fairodds.py` on every live `price.py` run, as out/<D>_fair.csv.
- Each run republishes only that file (RUNBOOK "Lineup lock" F).

**Contents:**
- For each player: the double-double chance (calibrated on 2025-26) and the triple-double chance.
- Ladders: points, rebounds, assists, threes, P+R+A, steals and blocks.
- A multi builder. Legs on the same player get the measured 2025-26 pair lifts; teammates' points get 0.97.

**Prices:** `collect_oddsapi.js` now also brings DD/TD yes-no prices (###OAPI_YESNO). Sportsbet, DraftKings and FanDuel hang them. The model's DD/TD can then be tested against real prices.

## Double-double combinations, checked across three seasons (6 Dec 2026)

**Setup:** each outcome's calibration was fitted on 2025-26, then tested on 2024-25 and on 2026-27 to 3 Dec.
- 2024-25: BigDataBall box scores, Dec 2024–Apr 2025, every second date, 8,887 player-games.
- 2026-27: 5,820 player-games.
- Simulations knew who played and were not anchored to market lines (2024-25 has no lines).

| Outcome | 2024-25 raw → calibrated | 2025-26 | 2026-27 | Own-season slope (25 / 26 / 27) |
|---|---|---|---|---|
| Double-double (any two) | 0.2033 → 0.2020 | 0.1823 → 0.1791 | 0.1740 → 0.1692 | 1.16 / 1.16 / 1.14 |
| 10+ pts & 10+ reb | 0.1658 → 0.1651 | 0.1474 → 0.1446 | 0.1385 → 0.1347 | 1.17 / 1.17 / 1.18 |
| 10+ pts & 10+ ast | 0.0701 → 0.0697 | 0.0639 → 0.0633 | 0.0626 → 0.0616 | 1.13 / 1.18 / 1.04 |
| 10+ reb & 10+ ast | 0.0254 → 0.0255 | 0.0214 → 0.0210 | 0.0195 → 0.0193 | rare, about neutral |
| Triple-double | 0.0241 → 0.0240 | 0.0210 → 0.0206 | 0.0195 → 0.0194 | rare, about neutral |

**Findings:**
- The raw sims over-price all of these: double-doubles ran 9–10% raw against 7–9% actual.
- The correction holds in both other seasons, and its slope is stable.
- This season's points & assists combos are a little high in the 15–40% band (small sample).
- The page caps each combination at the double-double chance.
