# AU bookmaker lag vs sharp prices, and the availability test (run 6 Dec 2026)

**Data:** Odds API snapshots from 10 Nov to 3 Dec 2026.
- Morning snapshot: about 4 h before tip. Close snapshot: about 10 min before tip.
- Games already started at a snapshot are dropped.
- "Fair" is Pinnacle no-vig, or the median of 2+ US books when Pinnacle has no price.

**1. Do AU books lag?** Yes, on props. 6,078 AU book-lines were seen at both snapshots.
- When fair moved, AU books moved about half as far (slope 0.54).
- When fair moved 3+ pp (15% of lines): AU moved the same way 83% of the time, by a median of 49% of the move. 12% didn't move at all.
- By book: Sportsbet 0.73, PointsBet 0.64, BetRight 0.60, Unibet 0.46, Ladbrokes 0.42, Neds 0.42.
- On game lines, AU and Pinnacle almost never hang the same number at the same time, and AU is almost never +EV against Pinnacle.

**2. Betting AU prices that beat fair:** not profitable in this sample.

| When | Bets | ROI | Mean EV vs fair |
|---|---|---|---|
| ~4 h out | 1,404 | −0.9% | 2.1% |
| ~10 min out | 848 | −5.3% | 2.8% |

US and Pinnacle prop prices aren't a reliable "truth" for props.

**3. Adding the model, and the availability leak:**
- Stale AU price plus model agreement looked like +10.4% (570 bets) when the model knew who played.
- With pre-news availability (anyone who missed the team's last game is out), it is +1.0% (546 bets). The model mostly "agreed" because it knew the late scratches.

**4. Key finding:** the same improved model on Nov 2026, scored against morning prices:

| Availability | Log-loss (market 0.6697) | Pure EV ≥ 8% | 25% weight, 2% edge |
|---|---|---|---|
| Knows who played | 0.6721 | +3.5% | +4.7% |
| Pre-news | 0.6847 | −3.4% | −4.5% |

The backtest edge depends on availability information. A live model with good injury news lands between the two. The old live record (−5.9% pure) sits at the pre-news end.

**5. Betting near tip, once availability is known:** same model, scored against the close snapshot (~10 min before tip). About 8,800 matched lines, Nov 2026, which is the tuning period.

| Availability | Pure EV ≥ 8% | Pure EV ≥ 15% | 50% weight, 5% edge | 25% weight, 2% edge |
|---|---|---|---|---|
| Knows who played (≈ betting after the inactive list) | +3.9% (1,683) | +3.6% (956) | +3.7% (1,050) | −0.2% (815) |
| Pre-news | −1.0% | −0.2% | +0.7% | −1.1% |

Takeaway: the realistic version of the edge is pricing after official inactives and starters are out (~30 min before tip), then betting AU books, which lag sharp moves. Next step is a live 0u test at lineup lock.
