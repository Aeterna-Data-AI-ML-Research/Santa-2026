#!/bin/bash
# autonext.sh : when the round-four autopilot ends, start the next one so new gains keep being submitted through the night
cd /Volumes/pics/kaggle/santa/elfsearch/cpp
while pgrep -f "autopilot.sh 2358" >/dev/null; do sleep 30; done
while [ "$(date +%H%M)" -gt 1200 ]; do sleep 30; done   # autopilot.sh compares HHMM, so start it after midnight
./autopilot.sh 0545
