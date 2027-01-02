#!/bin/bash
# restart_server.sh : stop the job server; benchkeep.sh starts it again within 2 minutes with the current code (running searches are not affected)
for p in $(ps -axo pid,command | grep -E "farm_maste[r][.]py 8766$" | awk '{print $1}'); do kill $p; done
S=/Volumes/pics/kaggle/santa/work
for i in $(seq 1 26); do sleep 5; curl -s -m 4 "http://127.0.0.1:8766/status?t=$(cat $S/farm/token)" | head -4 | cut -c1-130 | grep . && break; done
