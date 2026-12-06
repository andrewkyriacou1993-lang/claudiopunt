2024-25 NBA regular season (22 Oct 2024 - 13 Apr 2025), Odds API historical, one snapshot per game at tip minus 5 minutes.
Books: pinnacle, sportsbet, pointsbetau, ladbrokes_au, neds, tab, betright, unibet, draftkings, fanduel.
Markets: spreads, totals, points, rebounds, assists, threes, PRA. 1,233 games, ~86k credits (pulled 6 Dec 2026).
File: gzip of all slates joined; each starts "@@FILE oapih_<AEDT date>_morning.txt" (markets.py format: OAPI_EVENTS,
OAPI_GAMES, OAPI_PROPS). Split: zcat f | awk '/^@@FILE /{f=$2;next}{print > f}'
Backtest: python3 bottomup.py backtest --from 2024-11-15 --to 2025-04-13 --market <folder> --tag h25
(minutes_model.get needs the all-NaN-feature guard added 6 Dec 2026: no 2023-24 boxes, so "last season" features are empty.)
