# Live upgrade, 6 Dec 2026 (Andrew: make the model use news as soon as it is confirmed)

Changes to the live bottom-up bundle (`research/bottomup/bottomup_bundle.json`):
- **Improved model on by default** (`bottomup.py`): learned minutes, rate uncertainty 0.20, RATE_K 400 / HALF_LIFE 20, per-stat shrink, market anchor 0.5.
  - The anchor is applied in `price.py`, using the run's newest Odds API file (`markets.lines_from_file`).
  - `BU_ORIGINAL=1` restores the old model.
  - The pure run stays unanchored.
- **Official NBA injury report**: `collect_nbainjury.js` (browser, nba.com/players/injury-report) gives the newest league PDF, which is republished every 15 min.
  - `nba_injury.py b64|parse|diff` turns it into statuses and the changes since the last report.
  - `make_inputs.py` applies the newest `raw/nbainj/*.csv` over ESPN.
  - "Available" clears an out or questionable status, including RotoWire's.
- **Sharp-move alarm**: `sharp_alarm.py <older oapi> <newer oapi>` flags games where Pinnacle moved enough to suggest news.
  - Thresholds: props 5 pp on the same line, or the line moved 1.5; spread 1.0; total 2.0.
- **Lineup-lock record**: `track/bottomup_lock_track.csv`.
  - Pre-tip and news runs log the blend picks for games tipping within 50 minutes, AU books only, at that run's prices.
  - `track.py report --lock` reports it.
