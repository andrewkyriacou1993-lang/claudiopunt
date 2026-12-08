# Being selective on TAB same-game multis (7 Dec 2026)
Andrew: "they would have made negative if we blindly staked every player, how can we test and be selective".
Data: the model's backtest pair chances (out/*_joint.csv: 10+pts&10+reb, 10+pts&10+ast, 10+reb&10+ast) for 28,453 player-games over
2024-25 / 2026-27 (2025-26 joint file has no pair columns), joined to three seasons of Double-Double closing prices (dd/ddprices.psv).
No historical SGM prices exist, so this tests which FAIR PRICE to trust; the price test itself is the live TAB quote record.

1. The model's own pair chance is too high on longshots (actual / model):
   pts&reb: <5% 0.53, 5-10% 0.63, 10-20% 0.79, 20-35% 0.85, 35-50% 1.00, 50%+ 1.11
   pts&ast: 0.76 / 0.67 / 0.62 / 0.83 / 0.85 / 0.99 - too high almost everywhere (overall 0.75)
   Minutes: under 24 projected minutes pts&reb 0.68; 24-32 min ~1.0; 32+ 0.82.
   => "model fair beats TAB by 20%" mostly picks longshots the model overrates (George 8+/8+ at 34, Mitchell at 31).
2. Market-anchored fair = a book's Double-Double price with its margin removed (logit shift; TAB -0.516, TD -1.001; DK/FD ~-0.26)
   x the model's share of double-doubles that come through this pair (p_pair / p_dd). Calibrated and lower log-loss than the model:
   TAB-anchored, 2,907 / 1,625 / 1,013 player-games: pts&reb actual 0.164, model 0.184, anchored 0.164 (ll 0.3487 -> 0.3443);
   pts&ast 0.102 / 0.128 / 0.102 (0.2852 -> 0.2670); reb&ast 0.039 / 0.055 / 0.046 (0.1408 -> 0.1340).
3. Rule now in tabsgm.py: stake only when BOTH the model and the anchored fair beat TAB's SGM by 10%+, 28+ projected minutes,
   price <= 51. On the 7 Dec morning quotes this keeps 1 of 40 (James Harden 8+ reb & 8+ ast at 21.0: anchored fair 19.0, model 11.6).
   The two estimates disagree on most quotes (model likes stars' longshots; the anchor likes bench bigs whose TAB DD is short) -
   agreement is the filter.
4. Forward test: every quote logs model_ev and anch_ev; `python3 tabsgm.py report` splits by both, pair, minutes, spread.
   Review after ~3 weeks (~600 quotes). Next to add if needed: DK / FanDuel DD prices (lower margin) as the anchor instead of TAB's.

## Bench bigs (7 Dec 2026 12:14, Andrew: "look at players like Mara double double for OKC, I think there is value at big men off the bench")
- For bigs (model rebounds per minute >= 0.28), 98.2% of double-doubles are 10+ pts & 10+ reb, so TAB's pts&reb SGM is nearly the
  same bet as TAB's own Double-Double. TAB's 7 Dec quotes: bench bigs' SGM paid 2.0-2.7x their DD price (Mara 9.0 vs 3.30, Hayes
  10.0 vs 4.50, Bitadze 12.0 vs 5.50, Nurkic 5.0 vs 2.50); starters ~1.0-1.5x (Sabonis 1.52 vs 1.52, Kessler 1.75 vs 1.72).
- Three seasons of DD closes (best AU price), pts&reb hit rate by projected minutes and the ROI if the SGM paid 1.3 / 1.5 / 2.0x
  the DD price (per season 2024-25 / 2026-27):
  12-18 min: hit 3.9% vs DD implied 11.4%: -65% / -59% / -45% (loses)
  18-22 min: hit 12.4% vs 16.2%: +16% / +34% (+44/+17) / +78%
  22-26 min: hit 24.8% vs 25.6%: +24% / +43% (+24/+69) / +91%
  The DD singles themselves lose (bench bigs -27% at DD 2.50+): the edge is only in TAB's SGM paying more than its DD.
- Rule in tabsgm.py ("bench big"): pts&reb pair, rebounds per minute >= 0.28, 18-26 projected min, TAB SGM >= 1.5x TAB DD, SGM <= 26:
  1u. Model-free. SGM slate cap raised to 5u. On 7 Dec it picks Mara, Nurkic and Bitadze (Hayes 0.26 reb/min, Lopez 0.20 miss).

## Cut-off scan (9 Dec 2026, Andrew asked where 0.28 came from)
0.28 was a judgement call (about the top 15% of players by rebounds per minute), not fitted. Scan, bigs 18-26 projected min, return if TAB's SGM pays 1.5x / 2x the DD price (per season):
0.20: 1,038 pg, hit 12.9%, +27% (+37/+15) / +69% | 0.22: 864, 14.6%, +34% / +78% | 0.24: 697, 16.1%, +29% (+21/+39) / +71% | 0.26: 561, 18.7%, +44% / +92%
0.28: 431, 19.7%, +39% (+33/+49) / +86% | 0.30: 349, 20.6%, +29% / +72% | 0.32: 254, 22.8%, +32% / +75% | 0.35: 168, 23.8%, +21% (+3/+50) / +61%
Lowered to 0.24 (Andrew): more rotation bigs at the same kind of return.
