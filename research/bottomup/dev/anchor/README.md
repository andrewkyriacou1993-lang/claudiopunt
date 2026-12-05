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
