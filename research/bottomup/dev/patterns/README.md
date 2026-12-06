# Where do the model's winning bets come from? (6 Dec 2026)
Backtest picks with edge 8%+ at the best AU price (odds <= 6): 2024-25 (58k, 15 Nov - 13 Apr) and 2025-26 (31k), all lines.
Checked against the 2026-27 live record (bottomup_track, latest log per pick, 6.4k).
Held in both backtest seasons AND live:
- price: odds <= 2.50 +1.1% (+0.1 / +3.4; live +7.7%) vs 2.50-3.50 -4.0% (live >2.50 +2.0%)
- lines offered by 3+ books beat 1-2 book lines (+1.7% at 5+ books vs -0.8%)
Held in both backtest seasons (not checkable live yet):
- unders +1.2% vs overs -2.5%; edge 20%+ beats 8-20%; 18-28 min rotation players -1.3% (-1.3 / -1.2), overs on them -3.5%
- close games (spread < 4.5) -1.8%, extreme totals (<220, 236+) worse, back-to-back games +1.8%
Not real: teams. Opponent ROI season-to-season correlation -0.07; player's team +0.26. "vs HOU/LAL" +6.9% in both
backtests but games involving HOU/LAL are -8.6% live this season.

## Model + Pinnacle agreement (lines with a Pinnacle close, 2024-25 and 2025-26)
| filter | n | ROI | 24-25 | 25-26 |
|---|---|---|---|---|
| model edge 8%+ | 26,577 | +0.6% | -0.3% | +2.9% |
| ... and AU price at/above Pinnacle no-vig | 7,713 | +4.4% | +3.7% | +6.2% |
| ... but AU price below Pinnacle no-vig | 18,864 | -1.0% | -2.0% | +1.6% |
| ... and AU price beats Pinnacle by 3%+ | 3,362 | +5.3% | +3.8% | +10.0% |
| AU beats Pinnacle 3%+, no model | 8,687 | +2.5% | +1.6% | +4.8% |
Live 2026-27 has only 133 picks with a Pinnacle price logged: too few to judge yet.
