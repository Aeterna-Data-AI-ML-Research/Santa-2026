#!/bin/bash
# daychain4.sh : Kaggle rounds 33-36 for 30-31 Dec (user, 30 Dec: "keep improving our engine until we reach top 2%"). The account runs FIVE batch sessions at most, so every round
# uses four notebooks (1-4) and leaves one slot for the submission notebook. Round 33 waits for round 32 (notebook 1) and round 32b (notebooks 5 6 7), which all end at 15:00.
# Each plan is written when its round starts (mkplan8.py: records with the fewest earlier tries; mix20 is the class with first tries left). Hours are counted from 27 Dec 00:00.
cd /Volumes/pics/kaggle/santa/elfsearch/cpp; S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad
NBS="1 5 6 7" PUSH="1 2 3 4" NOX=1 WAIT=24000 PRE="python3 $S/mkplan8.py 33 8 4 32,32b eq39,mix20,mix30,mix40" ./nextr_c.sh 33 92 0 2>&1 | cut -c1-170 | tail -10
for r in "34 97 33" "35 102 34" "36 107 35"; do set -- $r
  NOX=1 WAIT=19000 PRE="python3 $S/mkplan8.py $1 8 4 $3 eq39,mix20,mix30,mix40" ./nextr_c.sh $1 $2 0 2>&1 | cut -c1-170 | tail -8
done; echo "$(date +%H:%M) day chain 4 done"
