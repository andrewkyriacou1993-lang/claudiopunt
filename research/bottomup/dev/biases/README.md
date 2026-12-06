# Market-bias scan (6 Dec 2026), pregame player props only

Data: 2025-26 closing props (Odds API: consensus de-vigged prob, best AU price), 2026-27 pregame props 10 Nov - 5 Dec
(oapih close where the game was still pregame, otherwise the morning snapshot), 2025-26 threes alternate ladders (AU books).
Flat 1u at the best AU price, odds <= 6, pushes and DNPs removed.

## 1. Overs are overpriced across the board
Overs hit 1.3pp less often than the de-vigged consensus says (78.9k lines). Blanket overs at the best AU price -7.8%, unders -2.7%.
No blanket bet is profitable, but the model needs a bigger edge on overs than on unders.

## 2. Season phase: big-line unders from January (needs confirming)
Big lines = points 20.5+, threes 2.5+, PRA 35.5+. 2025-26:
| | blanket unders | model under EV>=8% | model under EV>=8%, other lines |
|---|---|---|---|
| Oct-Dec | -3.1% (n 3,565) | -1.5% (n 1,107) | +0.9% |
| Jan-Apr | +4.2% (n 4,390) | +9.6% (n 1,692) | +2.5% |
Model overs EV>=8%: +3.3% Oct-Dec, -1.8% Jan-Apr. The model already sees the late-season drop (late big lines: market 0.475, model 0.42, actual 0.42).
One season only. 2026-27 so far (Nov) is too small to say. Confirm on 2024-25 Jan-Apr props before using it.

## 3. Things that did NOT hold up
Back-to-back unders (2025-26 +1.7% / -0.1% by half, 2026-27 -3.0%), away players, big underdogs, high/low totals,
market-favoured unders: no consistent profit at AU prices.

## 4. Longshot bias on threes alternate ladders (2025-26, 326k rungs)
| price | implied | hit | ROI |
|---|---|---|---|
| 1.0-1.5 | 81% | 74% | -9% |
| 2-3 | 41% | 35% | -15% |
| 5-8 | 16% | 11.5% | -28% |
| 8-15 | 9.7% | 6.5% | -33% |
| 15-30 | 4.9% | 2.8% | -41% |
Every book, both halves. Alt-ladder tails need a huge, proven model edge; SGM longshot legs carry the same tax.
