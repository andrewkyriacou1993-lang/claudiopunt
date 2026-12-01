#!/usr/bin/env bash
# usage: recheck.sh <sb result> <tab result> <pb result> <rwl result> <watchfile> [news]
set -e; cd "$(dirname "$0")"; D=2026-12-01; T=$(TZ=Australia/Sydney date +%I:%M%p | sed 's/^0//' | tr A-Z a-z); HM=$(TZ=Australia/Sydney date +%H%M)
python3 save_result.py "$1" raw/sportsbet.txt
python3 save_result.py "$2" raw/book_tab.txt
python3 save_result.py "$3" raw/book_pointsbet.txt
python3 save_result.py "$4" raw/rwlineups_${D}_${HM}.txt
python3 rwlineups.py --news $D | tail -20 || true
cp board/history.csv raw/history_before.csv
if [ "$6" = "news" ]; then BET_TRIGGER=news ./run_daily.sh $D "$T" topup > raw/run_${HM}.log 2>&1 || true; else ./run_daily.sh $D "$T" topup > raw/run_${HM}.log 2>&1 || true; fi
grep -E "^done:|site:|not logged|WARNING|RotoWire has|TOP STACK|Traceback|Error" raw/run_${HM}.log | head -20
python3 watch_alert.py --date $D --watch "$5" --before raw/history_before.csv
python3 clean_news.py $D | tail -1 || true
python3 closes_sync.py due $D
