# Fair-odds page (6 Dec 2026)

**What it is:** a private Claude page, https://claude.ai/artifact/HJdtPy7Tg33yCTkFzXtQuD (slug 84089833-c454-44fd-a4c9-24e4bbf1cb88). It shows `data/fairodds.csv`.
- That file is written by `fairodds.py` on every live `price.py` run, as out/<D>_fair.csv.
- Each run republishes only that file (RUNBOOK "Lineup lock" F).

**Contents:**
- For each player: the double-double chance (calibrated on 2025-26) and the triple-double chance.
- Ladders: points, rebounds, assists, threes, P+R+A, steals and blocks.
- A multi builder. Legs on the same player get the measured 2025-26 pair lifts; teammates' points get 0.97.

**Prices:** `collect_oddsapi.js` now also brings DD/TD yes-no prices (###OAPI_YESNO). Sportsbet, DraftKings and FanDuel hang them. The model's DD/TD can then be tested against real prices.
