# Filter scan over two backtest seasons (7 Dec 2026)
Model picks EV 8%+ at the best AU price, 2024-25 + 2025-26, one pick per player / stat / side / day (66,850). 20 features
(stat, side, odds, edge, books, role/minutes, spread, total, rest, home/away, opponent and team strength, teammates out, line size,
star, sharp price, tracking, matchup, core, season phase), every single value and every pair (2,023 filters, n >= 400).
**How many are real?** Shuffling results within each season (no real effect) and re-running:
| bar (both seasons, n >= 300 / 150) | real | by chance |
|---|---|---|
| ROI > 3% + pooled > 2 SE | 126 | 39 |
| min ROI >= 5% | 43 | 14 |
| min ROI >= 7% | 13 | 1 |
| min ROI >= 10% | 3 | 0.2 |
**The 13 at 7%+ in both seasons** (24-25 / 25-26): beats Pinnacle & tracking agrees (+14.8 / +19.9); back-to-back & tracking agrees
(+10.8 / +12.5); vs 60%+ team & beats Pinnacle (+10.5 / +13.5); 5+ books & matchup agrees (+8.8 / +16.2); line <= 3 & tracking
agrees (+11.3 / +8.7); 34+ min & beats Pinnacle (+8.2 / +26.0); star 22+ ppg & beats Pinnacle (+8.1 / +19.9); rebounds & beats
Pinnacle (+7.9 / +9.4); back-to-back & 14-22 ppg (+8.6 / +7.6); edge 35%+ & back-to-back (+7.5 / +7.4); odds 2.00-2.50 & tracking
agrees (+8.3 / +7.4); edge 8-12% & tracking agrees (+9.5 / +7.2); 5-9 pt underdog & beats Pinnacle (+7.1 / +18.1).
Nearly all are the tiers' own signals (sharp price, tracking, matchup) in combination. Inside the tiers: Tier A +9.2%, Tier B +6.3%;
Tier B vs a 60%+ team +12.0% (unders +11.0%: +5.7 / +19.7) -> adopted as Tier A. Back-to-backs add nothing inside the tiers.
New Tier A (2 signals OR under vs 60%+ team): ~7 a day, +9.9% (+5.8 / +16.9); new Tier B ~15 a day, +5.2% (+4.1 / +7.8).
