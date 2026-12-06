# Who absorbs minutes when a rotation player is out (run 6 Dec 2026)

**Data:** BigDataBall lineup stints, 2024-25 to 2026-27.

**Method:** for each teammate, the share of court time in past stints (last 60 team games, half-life 20, games he played) with tonight's outs off court. A rotation player out = 20+ min a game over the team's last 10 games, and not on court tonight. Compared with the improved model's expected minutes, which already use learned minutes plus each player's minutes in games the out player missed.

**Stints alone are worse than the model.** Out games: MAE 6.06 vs the model's 4.70.
- The reason: a star's off-court stints are mostly his rest periods inside games, when bench units play. Starters' share there understates what they get when he misses the whole game.

**A light 10% blend into the model's minutes:**

| | Minutes MAE, out games | Prop log-loss, out games | Props where minutes moved 3%+ | Pure EV ≥ 8% |
|---|---|---|---|---|
| 2025-26, Jan–Apr | 4.838 → 4.771 | 0.6871 → 0.6856 | 0.6935 → 0.6836 | −0.3% → +0.3% |
| 2026-27, Nov | 4.577 → 4.528 | 0.6778 → 0.6780 | no change | +0.1% → −0.3% |

The blend weight was fitted on Oct–mid Jan 2025-26. Learned corrections (linear, GBM) did not carry over to 2026-27.

**Side finding:** in games with a rotation player out, the model trails the market by more than usual (log-loss gap ~0.010 vs ~0.0065 overall). The closing market already prices redistribution well.

**Verdict:** small and inconsistent gain. Using it live would also need lineup stints every day (BigDataBall is updated by hand, or ESPN play-by-play would need rebuilding into stints). Not adopted.
