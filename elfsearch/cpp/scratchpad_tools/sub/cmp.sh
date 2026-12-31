#!/bin/bash
# cmp.sh SECS : old fitter against the new one on 6 near sets and 6 far sets; the local bench job is paused meanwhile
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad
J=$(pgrep -P 85146 | head -1); [ -n "$J" ] && kill -STOP $J
cd /Volumes/pics/kaggle/santa/elfsearch/cpp
awk 'NR%3==1' $S/sub/near.txt | head -6 > $S/sub/t_near.txt
awk 'NR%17==2' $S/sub/cases59.txt | head -6 > $S/sub/t_far.txt
for f in near far; do for b in ./sched $S/sub/sched2; do echo "== $f $(basename $b)"; python3 $S/sub/s2test.py $1 48 $b 6 $S/sub/t_$f.txt | tail -1; done; done
[ -n "$J" ] && kill -CONT $J
echo done
