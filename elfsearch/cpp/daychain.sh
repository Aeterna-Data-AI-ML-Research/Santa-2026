#!/bin/bash
# daychain.sh : Kaggle reheat rounds on 28 Dec without supervision. reheatplan.py writes the plan from the latest wins; nextr.sh waits for the previous
# round, merges its gains and pushes the new one. Hours are counted from 27 Dec 00:00 (35 40 = 28 Dec 11:40).
cd /Volumes/pics/kaggle/santa/elfsearch/cpp; S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad
for r in "21 35 40 0" "22 39 55 0"; do set -- $r
  echo "$(date +%H:%M) $(python3 reheatplan.py $1 $4 | cut -c1-400)"
  WAIT=18000 ./nextr.sh $1 $2 $3 2>&1 | cut -c1-170 | tail -7
done; echo "$(date +%H:%M) day chain done"
