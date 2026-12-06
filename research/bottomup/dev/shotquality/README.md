# Shot quality / three-point luck vs threes props, 2025-26 (run 6 Dec 2026)

**xFG model.** Distance, corner, pullup, step-back and running, from pbp; fitted on 2024-25.
- Barely beats flat 3P%: log-loss 0.6532 → 0.6526, xFG sd 3%.
- The data has no defender or catch-and-shoot info.

**Recent shooting luck** (last 10 games, makes minus expected), on 7,645 threes lines:
- Market residual corr: +0.002. The market already ignores hot/cold streaks.
- Model residual corr: −0.03. The model chases hot shooting slightly.
- A luck correction fitted Oct–mid Jan did NOT help the rest of the season. ROI fell 9.2% → 5.2%, log-loss 0.6713 → 0.6717.

**What did work:** a simple recalibration of the threes probabilities, fitted first half and tested second half.
- Log-loss 0.6713 vs market 0.6727, so it beats the market on threes.
- EV≥8% ROI +9.2% on 1,078 bets.
