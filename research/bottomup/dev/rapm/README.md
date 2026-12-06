# Player impact ratings (RAPM) vs spreads, 2025-26 (run 6 Dec 2026)

Setup:
- Ridge regression on two-sided lineup segments, with 2024-25 as a half-weight prior.
- Refit weekly, walk-forward.
- Team rating = minutes-weighted sum over tonight's players.

Results, 1,122 games vs the Pinnacle-first closing margin:

| Ridge λ | corr(pred−mkt, result−mkt) | lineup-change delta corr |
|---|---|---|
| 1000 | −0.017 | +0.000 |
| 3000 | −0.041 | −0.007 |
| 10000 | −0.040 | −0.021 |

Any blend made the market worse (RMSE 13.97 → 13.98+). Closing spreads already price who plays. No edge; not adopted.
