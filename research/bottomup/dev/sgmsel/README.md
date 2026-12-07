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
