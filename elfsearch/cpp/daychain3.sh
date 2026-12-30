#!/bin/bash
# daychain3.sh : Kaggle from-scratch rounds 27-31 through 29-30 Dec (user, 29 Dec 07:40: "keep research to increase score"). Same method as nightchain2.sh:
# nextr.sh waits for the previous round, merges its gains, then PRE writes a fresh plan from the latest wins. Hours are counted from 27 Dec 00:00.
cd /Volumes/pics/kaggle/santa/elfsearch/cpp; S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad
for r in "27 62 40 75" "28 67 30 100" "29 72 20 125" "30 77 10 150" "31 82 0 175"; do set -- $r
  PRE="python3 softplan.py $1 $4" WAIT=19000 ./nextr.sh $1 $2 $3 2>&1 | cut -c1-170 | tail -8
done; echo "$(date +%H:%M) day chain done"
