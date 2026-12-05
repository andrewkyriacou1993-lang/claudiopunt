# Learned minutes model (5 Dec 2026) - NOT switched on

`minutes_model.py` + `bottomup_learned.py` (bottomup.py with the learned minutes wired in: USE_LEARNED_MIN, MIN_RW_W = 0).
The live runs use `bottomup_bundle.json` one folder up, which does NOT contain these changes.

Backtest 10 Nov - 3 Dec 2026 (trained only on earlier games; perfect availability):
- Minutes, rotation players (15+ min, 2,769): old 4.11 MAE / -0.96 bias; learned 3.91 (no lineup), 3.78 (lineup known).
- All players who played (3,617) vs the live board's logged minutes: live 5.27 / -2.14, learned 4.21 / 4.04;
  RotoWire 5.58 / -1.81; any RotoWire blend made it worse.
- Inside the full model the props did NOT get closer to the bookie lines (side hit vs line: pts 51.5% -> 50.7%,
  P+R+A 51.9% -> 51.7%); the sims re-add most of the minutes error (4.11 -> 4.10 after the simulation).
- Also found: the bottom-up game totals run ~10 points high (proj 234.6 vs actual 224.1 on 171 games).
To use: copy both files into ~/nba_model/bottomup/ (bottomup_learned.py as bottomup.py).
