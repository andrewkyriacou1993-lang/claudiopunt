# 2025-26 out-of-sample check (run 6 Dec 2026)

Every 2nd date, 28 Oct 2025 – 12 Apr 2026 (79 dates, 593 games, 78,862 graded prop lines).
- Market: last season's closing prices, 8 AU books + Pinnacle. Consensus = median no-vig.
- Prior season: 2024-25 box scores (private data, not in this repo).
- Settings were tuned on Nov 2026, so 2025-26 is unseen. Walk-forward, 3,000 sims.
- Availability is perfect: anyone who didn't play is treated as out.

| | original | anchored only | improved (learned min + RATE_SD .2 + RATE_K 400/HL 20 + per-stat k + anchor .5) |
|---|---|---|---|
| log-loss gap vs market | +0.0260 | +0.0203 | **+0.0065** |
| calibration slope | 0.42 | 0.47 | 0.72 |
| corr(model−mkt, result−mkt) | +0.027 | +0.035 | +0.042 |
| total MAE / margin MAE | 18.0 / 13.4 | 14.1 / 10.7 | 14.1 / 10.8 |
| pure EV≥8% at best AU price | −0.5% (22.7k) | −0.3% (22.1k) | **+2.5% (18.0k), 90% CI +1.0 to +4.1** |
| pure EV≥15% | −0.2% | +0.9% | **+4.5% (10.0k), CI +2.5 to +6.5** |

Improved, EV≥8%:
- First half +3.5%, second half +1.5%.
- Unders +3.8%, overs −0.8%.
- By stat: threes +8.0%, rebounds +3.2%, P+R+A +2.0%, points +1.9%, assists −0.4%.

Baselines at the best AU price:
- All overs: −7.8%.
- All unders: −2.7%.

The model's picks beat both baselines by about 6 points. Blending into the market at 0.25 also improves on the market (−0.0011 log-loss).

Bets are deduplicated per player, stat and side. The CIs come from a bootstrap by date.

Caveat: perfect availability, so live results will be lower.
