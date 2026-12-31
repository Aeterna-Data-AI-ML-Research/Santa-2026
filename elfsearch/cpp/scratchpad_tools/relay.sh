#!/bin/bash
# relay.sh END : when the loops that end at 16:00 on 28 Dec stop, start them again to run until END (user, 28 Dec 08:25: "keep the farm running till 20:00")
cd /Volumes/pics/kaggle/santa/elfsearch/cpp; S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad
( while pgrep -f '^/bin/bash ./pubwatch.sh 1798466400' >/dev/null; do sleep 30; done; ./pubwatch.sh $1 >> $S/night/pubwatch.log 2>&1 ) &
( while pgrep -f '^/bin/bash ./daychain.sh' >/dev/null; do sleep 60; done; while [ $(date +%s) -lt 1798465200 ]; do sleep 60; done
  echo "$(date +%H:%M) $(python3 reheatplan.py 23 | cut -c1-300)" >> $S/night/chain.log; WAIT=18000 ./nextr.sh 23 43 55 2>&1 | cut -c1-170 | tail -7 >> $S/night/chain.log ) &
wait
