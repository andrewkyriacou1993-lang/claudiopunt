#!/usr/bin/env bash
# usage: watchsave.sh <tool-result file>  -> saves raw/watch_D_HHMM.txt, lineups, espn (if ###INJURIES), prints summary
set -e; cd "$(dirname "$0")"; D=2026-12-01; HM=$(TZ=Australia/Sydney date +%H%M)
python3 save_result.py "$1" raw/watch_${D}_${HM}.txt >/dev/null
F=raw/watch_${D}_${HM}.txt
sed -n '/###LINEUPS/,/###INJURIES/p' $F | grep -v '^###INJURIES' > raw/lineups_${D}.txt
if grep -q '^###INJURIES' $F; then sed -n '/###INJURIES/,$p' $F > raw/espn.txt; echo "espn.txt replaced"; fi
echo "WATCHFILE=$F"; sed -n '/###WATCH/,/###LINEUPS/p' $F | grep -v '^###LINEUPS'
python3 closes_sync.py due $D
