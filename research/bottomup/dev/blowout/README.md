# Minutes in lopsided games (run 6 Dec 2026)

**Data:** improved model (knew who played) vs actual minutes, by closing spread size and final margin. Spreads are from BigDataBall.

**2025-26 bias:** in games with a 12.5+ spread, starters (28+ expected minutes) played 2.05 min fewer than the model said and scored 0.9 fewer points; bench players played 1.6 min more.

**Correction:** fitted on Oct–mid Jan 2025-26. Starters −0.163 min, role players −0.049, bench +0.144, per point of spread beyond 4.

| | Starter bias at 8.5+ spreads | Minutes MAE at 8.5+ spreads | Prop log-loss at 8.5+ spreads | EV ≥ 8% |
|---|---|---|---|---|
| 2025-26, Jan–Apr | −1.72 → −0.38 | 4.488 → 4.439 | 0.6868 → 0.6877 | +1.8% → +1.9% |
| 2026-27, Nov | −0.57 → +0.58 (overshoots) | 4.492 → 4.519 | 0.6730 → 0.6765 | +3.5% → +2.9% |

Using the opening spread instead gives the same result.

**Verdict:** the minutes effect is real but smaller this season, and the prop market already prices it. No gain against lines. Not adopted.
