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
**2024-25 check (pulled 6 Dec, closing props at tip-5min, model backtest 15 Nov - 13 Apr):**
| model picks, main lines | 2024-25 Nov-Dec | 2024-25 Jan-Apr | 2025-26 Nov-Dec | 2025-26 Jan-Apr |
|---|---|---|---|---|
| overs EV>=8% | -1.7% (3,473) | -3.7% (8,061) | +3.2% (1,987) | -0.4% (2,601) |
| unders EV>=8%, big lines | +1.9% (605) | +2.1% (1,141) | -1.2% (321) | +11.4% (504) |
| unders EV>=8%, other | 0.0% (5,845) | +1.1% (15,669) | +3.2% (4,265) | +4.9% (6,228) |
| threes 2.5+ unders, blanket | -4.5% (337) | **+7.4% (725)** | -0.6% (159) | **+15.4% (206)** |
| threes 2.5+ unders, model EV>=4% | +3.6% (150) | **+12.3% (355)** | -5.6% (65) | **+24.1% (73)** |
Held in both seasons: overs get worse from January (2-3.5pp drop) and lose money; threes 2.5+ unders from January.
Did NOT hold: the big +9.6% on big-line unders was mostly 2025-26; 2024-25 only +2%.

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
