# Opening-to-closing line movement (run 6 Dec 2026)

**Data:** opening and closing spreads and totals for 2,789 regular-season games (2024-25, 2025-26, 2026-27 to 3 Dec), from the private BigDataBall team files. The three "line movement" columns are just the close, so timing within the day can't be studied.

**How much lines move:**
- Spreads move by 1.5 pts on average. About two-thirds of games move at least 1 pt, and about 16% move 3+.
- Totals move by 2.7 pts on average. About 40% of games move 3+.
- The close is sharper than the open: margin MAE 10.9 → 10.7, total MAE 14.7 → 14.3.

**What knowing the direction is worth:** betting the opening number in the direction the line later moved (moves of 1+ pt):

| Season | Spreads | Totals |
|---|---|---|
| 2024-25 | 57.0% | 58.2% |
| 2025-26 | 58.9% | 58.2% |
| 2026-27 | 55.8% | 60.4% |

Break-even is 52.4%. That gap is the value of closing line value.

**Following the move at the close:** the close still under-reacts slightly (result − close on the move: slope +0.17 spread, p 0.16; +0.16 total, p 0.06).
- Totals that moved 2+ pts hit 53.2% at the close (n 1,695); 3+ hit 52.7%.
- Spreads that moved 3+ hit 53.7% (n 449).
- This is about break-even at AU prices. Not worth acting on alone.

**Can the bottom-up model (pre-news availability) predict the move?** 772 games, 2025-26 sampled plus Nov 2026.

| | corr(model − open, close − open) | Avg CLV | Win rate at open |
|---|---|---|---|
| Spreads | +0.05 (n.s.) | +0.1 pt | ~50% |
| Totals | **+0.28** (p<0.001) | +0.5 pt | 48% |

- On totals, the line moves our way 50% vs 43% against.
- The model overshoots on totals: corr(model − close, result − close) is −0.05.
- Verdict: no betting edge at the open from the model alone.

**Conclusion:** most movement is injury and lineup news. The open-line edge comes from reacting to news before AU books adjust, not from the box-score model.
