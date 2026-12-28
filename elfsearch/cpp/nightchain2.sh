#!/bin/bash
# nightchain2.sh : Kaggle from-scratch rounds through the night of 28-29 Dec (user, 28 Dec 18:10: "keep it running and research till tomorrow 10am").
# nextr.sh waits for the previous round, merges its gains, then PRE writes a fresh plan from the latest wins. Hours are counted from 27 Dec 00:00.
cd /Volumes/pics/kaggle/santa/elfsearch/cpp; S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad
for r in "24 48 30 0" "25 53 10 25" "26 57 50 50"; do set -- $r
  PRE="python3 softplan.py $1 $4" WAIT=19000 ./nextr.sh $1 $2 $3 2>&1 | cut -c1-170 | tail -8
done; echo "$(date +%H:%M) night chain done"
