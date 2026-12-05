# Market-anchored bottom-up model (5 Dec 2026) - NOT switched on in the live runs

Idea from analytics.bet "My First Model": pin the player projections to the sharp game market.
`bottomup_anchor.py` = the live bottomup.py + `project_anchored()`: each game is projected once, then possessions are scaled by
(market total / model total)^w for both teams and each team's points per possession by the rest, so team points match the
team totals implied by Pinnacle's spread + total (`markets.py`, price skew included; median line when Pinnacle is missing).

Backtest: US dates 9 Nov - 2 Dec 2026, 176 games, 8:20am Odds API snapshots (Drive oapih_2026-11-10_to_12-03.tgz),
perfect availability (players who did not play are Out - flatters every version equally), 35,922 settled prop lines.
`python3 bottomup_anchor.py backtest --from 2026-11-09 --to 2026-12-02 --sims 3000 --market <oapih raw> --anchor 0.5 --tag w05`
then `python3 evalprops.py`.

| | old | anchored w=0.5 |
|---|---|---|
| game total bias / MAE | +9.6 / 18.2 | +0.7 / 14.1 |
| game margin MAE | 12.9 | 10.8 |
| prop mean model chance (actual hit 48.8%) | 51.2% | 48.7% |
| prop log-loss model (market 0.6697) | 0.6839 | 0.6806 |
| 25% model + 75% market log-loss | 0.6688 | 0.6683 (beats the market in both halves and every stat) |
| pure model EV 8%+ at best AU price | -0.6% on 7,300 | +0.3% on 7,106 |
w = 0, 0.5, 1 all similar; 0.5 best log-loss. Game lines become the market by construction (no game-line edge from this).

## Improvement round, 5 Dec 2026 evening (same backtest; tuned on this window - must be re-checked on another season)
Prop log-loss, model on its own (market 0.6697; lower is better):
| step | log-loss | calibration slope (1 = right) | pure model EV 8%+ at best AU price |
|---|---|---|---|
| original | 0.6839 | - | -0.6% on 7,300 |
| + market anchor (w 0.5) | 0.6806 | 0.62 | +0.2% on 7,106 |
| + rate uncertainty RATE_SD 0.20 | 0.6788 | 0.68 | +0.3% on 6,809 |
| + learned minutes (minutes_model.py) | 0.6766 | 0.72 | +1.4% on 6,302 |
| + rates: RATE_K 1600 -> 400, HALF_LIFE 8 -> 20 | 0.6722 | 0.83 | +3.2% on 5,095 |
| + per-stat shrink (stl/blk x4, reb x1.5) | 0.6721 | 0.83 | +3.1% on 5,087 |
Both halves of the window improve at every step. Run:
LEARNED_MIN=1 RATE_SD=0.20 BU_RATE_K=400 BU_HALF_LIFE=20 RATE_K_MULT='{"stl":4,"blk":4,"reb":1.5,"oreb":1.5}' \
  python3 bottomup_anchor.py backtest --from 2026-11-09 --to 2026-12-02 --sims 3000 --market <oapih raw> --anchor 0.5 --tag x
Found: the model's disagreements with the market are worth nothing when a player's last-5 minutes are falling (it lags role cuts).

## Falling minutes (5 Dec 2026, late)
`fall.py ps1`: with the improved settings the model's disagreements with the market now carry weight when a player's last-5
minutes fell 1.5-4 below his season (gap weight -0.03 -> 0.28; 4+ falls 0.20, n=466). Remaining bias in 4+ falls: minutes
+0.6 too high, points per minute 14% too low (n=138 player-games - small).
`calib.py ps1`: walk-forward calibration layer (logistic on model logit + stat; + minutes-trend terms) - log-loss 0.6717 ->
0.6710 / 0.6709; trend terms add ~nothing; betting EV 8%+ +1.7% raw vs +1.0% calibrated (same days). Not adopted.
Fading minutes trends at the main line (overs after 3-4+ minute falls, unders after rises) at best AU price: -6.5% to +1.2%,
flips between halves - no edge.
