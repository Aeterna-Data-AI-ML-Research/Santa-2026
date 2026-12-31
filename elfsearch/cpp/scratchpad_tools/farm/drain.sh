#!/bin/bash
# drain.sh MINUTES : farm shutdown (user, 29 Dec 18:05: "you can stop the farm"). A job server that hands out NO new jobs (END one minute ahead) stays up for
# MINUTES so the searches still running on the home machines can report, then it is stopped.
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; cd /Volumes/pics/kaggle/santa/elfsearch/cpp/farm
END=$(( $(date +%s) + 60 )) nohup python3 farm_master.py 8766 >> $S/farm/master.log 2>&1 &
P=$!; echo "$(date +%H:%M) drain: job server $P takes results only" >> $S/farm/farm.log; sleep $(( $1 * 60 ))
kill $P; echo "$(date +%H:%M) farm stopped" >> $S/farm/farm.log; date +%H:%M
awk 'NR>1975' $S/farm/farm.log | grep -c " run "; awk 'NR>1975' $S/farm/farm.log | grep "kaggle win" | cut -c1-60,110-190; tail -5 $S/farm/farm.log | cut -c1-150
