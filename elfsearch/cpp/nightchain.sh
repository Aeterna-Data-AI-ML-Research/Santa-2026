#!/bin/bash
# nightchain.sh : run Kaggle rounds 17-21 through the night of 27-28 Dec without supervision. Each round uses scratchpad plan_rN.json if it is already
# there (written by hand), else autopick.py writes it; nextr.sh waits for the previous round, merges its gains and pushes the new one.
# Hours above 23 mean 28 Dec (time.mktime normalizes them).
cd /Volumes/pics/kaggle/santa/elfsearch/cpp; S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad
for r in "17 22 0" "18 24 8" "19 26 16" "20 28 24" "21 29 50"; do set -- $r
  [ -s $S/plan_r$1.json ] && echo "$(date +%H:%M) round $1: plan was written by hand" || echo "$(date +%H:%M) $(python3 autopick.py $1 | cut -c1-300)"
  WAIT=10800 ./nextr.sh $1 $2 $3 2>&1 | cut -c1-170 | tail -7
done; echo "$(date +%H:%M) chain done"
