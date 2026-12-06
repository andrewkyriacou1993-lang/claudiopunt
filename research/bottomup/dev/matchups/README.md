# Pace, defence vs position and player-vs-team history (6 Dec 2026)
135k closing props (2024-25, 2025-26, 2026-27 to 5 Dec) and the model's backtest picks (EV 8%+, both backtest seasons).
**Against the market alone:** nothing profitable. Game pace, what the opponent allows to the position (per minute, season to
date) and a player's history vs the team are already in the closing price (over-rate vs market moves <= 3pp across fifths;
overs still lose). Weak pass defences: assists over-rate +1pp (24-25, 25-26) but -1 to -2pp this season.
**On top of the model (picks agreeing vs disagreeing, top/bottom quarter):**
| factor | agrees | disagrees |
|---|---|---|
| assists vs defence | +4.1% (+2.8 / +6.0) | -5.0% (-4.9 / -5.1) |
| rebounds vs defence | +4.4% | +1.5% |
| rebounds vs game pace | +5.7% (+3.9 / +10.7) | -0.7% |
| PRA vs game pace | +2.9% | -3.9% (-3.1 / -6.1) |
| points vs game pace | +1.4% | -1.8% |
| player vs team history | mixed (assists agreeing -6.6%) | - |
Adopted: assists defence disagree -> stake 0; rebounds / PRA pace disagree -> half stake (price.py matchup_rule).
