# pbpstats.com download (started 5 Dec 2026, Andrew: "can you download all the data from this website")

What: per-game PLAYER and LINEUP stats for every regular-season NBA game, 2024-25, 2025-26 and 2026-27 (about 2,790 games; Andrew 5 Dec: "2 past seasons and the current season"), from the
public API behind pbpstats.com (api.pbpstats.com/get-game-stats, Type=Player and Type=Lineup; FullGame only; count stats
only - percentages and frequencies dropped, they can be rebuilt). Includes real possessions on court (OffPoss/DefPoss),
shots by zone (at rim, short/long mid-range, corner/arc 3), assisted/unassisted points, putbacks, rebounds by shot type,
usage inputs, and every 5-man lineup's minutes and possessions.

How it runs: a background loop in the built-in browser on Andrew's PC (tab on www.pbpstats.com), one request at a time
(~7-8 games a minute: the API takes ~3 s a request and failed under 3 parallel streams), saving each game to the page's
IndexedDB 'pbpdl'. Order: 2026-27, 2025-26, then 2024-25. Needs the PC on, the Claude app open and that tab
left open; if the tab closes, re-start the loop (it skips games already saved). Status: `JSON.stringify(window.__PBPDL)`.

Export: export_pbpdl.js (one season, 300 games per chunk) -> save_result.py -> research/pbpstats/<season>_<chunk>.psv.gz here.
Not the whole site: possession-by-possession data back to 2000-01 would be millions of requests; this is the part the
bottom-up model can use (minutes / role, usage when team-mates sit, shot mix).
