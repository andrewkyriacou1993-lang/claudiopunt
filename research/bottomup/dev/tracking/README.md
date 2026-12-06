# NBA.com tracking stats vs the closing line (6 Dec 2026)
60,056 player-games (NBA.com leaguedashptstats per day: Passing, Rebounding, Possessions), 22 Oct 2024 - 5 Dec 2026.
Luck = what the chances say minus what happened, per game, this season, half-life 15 games, 10+ games:
ast_luck = potential assists x 0.551 (league conversion) - assists; reb_luck = rebound chances x 0.626 - rebounds.
## Market test (closing main lines, 3 seasons, over-rate minus the market's de-vigged chance)
| assists luck fifth | n | vs market | 24-25 | 25-26 | 26-27 | overs | unders |
|---|---|---|---|---|---|---|---|
| luckiest | 4,080 | -3.4pp | -3.9 | -2.9 | -1.8 | -10.2% | +3.0% |
| unluckiest | 4,080 | +3.0pp | +2.4 | +5.3 | +2.2 | +2.4% | -9.7% |
Rebounds: luckiest -3.3pp (unders +2.8%), unluckiest +0.3pp. Touch trend (last 5 vs season): nothing.
## On top of the model (backtest picks EV 8%+)
| | agrees | disagrees | neutral |
|---|---|---|---|
| assists | +5.6% (2,237; +6.8 / +4.1) | -6.7% (2,558; -4.5 / -10.0) | +0.2% |
| rebounds | +7.9% (2,186; +10.2 / +5.7) | -4.2% (3,457; -4.2 / -4.1) | +3.6% |
| PRA (assist luck) | +2.0% | -4.0% | -0.6% |
Adopted 6 Dec 2026 in price.py: disagree -> stake 0, agree -> priority +1.
