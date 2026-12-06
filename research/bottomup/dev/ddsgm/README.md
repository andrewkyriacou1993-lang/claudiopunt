# Double-doubles, triple-doubles and same-game pairs (2025-26 out-of-sample, run 6 Dec 2026)

Improved bottom-up model, 79 dates, perfect availability. `bottomup_anchor.py backtest` now writes `out/<tag>_joint.csv`.

There is no DD/TD odds archive yet, so this checks calibration against results only, not against prices.

**Double-doubles** (12,564 player-games):
- Log-loss: model 0.1825 vs player's own history 0.2061 vs constant 0.2617.
- Raw model overprices the 5–20% band (says 14%, actual 9%).
- Logistic calibration fitted on Oct–mid Jan and tested on the rest: 0.1849 → 0.1809, buckets line up.

**Triple-doubles:** model 0.0210 vs history 0.0240.

**Same-game pairs:** the sims overstate most correlations. Use market no-vig marginals × a fitted lift.

| Pair | Lift (first half) | Lift (second half) |
|---|---|---|
| pts+tpm | 1.47 | 1.43 |
| pts+reb | 1.12 | 1.09 |
| reb+ast | 1.11 | 1.05 |
| pts+ast | 1.05 | 1.04 |
| ast+tpm, reb+tpm | 1.00 | 1.00 |
| teammates' pts (top two scorers) | 1.02 | 0.94 |

Next: collect DD/TD and SGM prices at 0u, then compare.
