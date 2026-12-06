# Double-double / triple-double prices vs the model (6 Dec 2026)
Odds API closing prices (tip - 5 min), all three seasons (2024-25, 2025-26, 2026-27 to 5 Dec), ~110k credits; 14,827 DD and
3,853 TD player-games matched to the model's calibrated chances (backtest runs ddc25 / v_imp2 / ddc27).
- Calibration is fine on average (DD model 13.5% vs actual 13.7%; TD 3.4% vs 3.5%), but against the PRICE the model loses:
  DD log-loss model 0.3091 vs market 0.3049. Where the model is well above the market (top fifth): model 19.6%, market 13.2%,
  actual 14.1% - the market is right.
- Blanket Yes at the best AU price: DD -31.7%, TD -51.5% (huge margins). Model edge 5%+: DD -16.2% (-8.3 / -13.7 / -32.1 by
  season), TD -41%. With "AU price >= best US price": DD +0.9% +-7.6 (+23.5 / -6.8 / -27.0) - not consistent.
- Verdict: no double-double or triple-double singles. Tracked only.
- Two-leg same-player SGMs (e.g. 10+ reb & 10+ ast at TAB): real joint hit rate vs multiplying the legs, three seasons, after the
  legs' own calibration: reb & ast x1.27, pts & reb x1.13, pts & ast x1.05. If a book prices the SGM as leg x leg, positively
  linked pairs are overpriced in the punter's favour. Not testable on history (no SGM quotes); needs live TAB SGM quotes logged.
