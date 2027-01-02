#!/bin/bash
# up.sh : start the job server (kept alive by benchkeep.sh) and this Mac's five-slot worker, both from the project folder
S=/Volumes/pics/kaggle/santa/work; D=/Volumes/pics/kaggle/santa/elfsearch/cpp; END=1798955183
( cd "$D/farm" && nohup ./benchkeep.sh $END > /dev/null 2>&1 < /dev/null & )
sleep 6; ( cd "$S/lw" && NAME=mac-local MASTER=http://127.0.0.1:8766 TOKEN="$(cat "$S/farm/token")" SLOTS=5 nohup python3 worker.py mac-local >> worker.log 2>&1 < /dev/null & )
sleep 40; curl -s -m 8 "http://127.0.0.1:8766/status?t=$(cat $S/farm/token)" | head -5 | cut -c1-130; tail -3 $S/farm/master.log | cut -c1-160; tail -4 $S/farm/farm.log | cut -c1-150
