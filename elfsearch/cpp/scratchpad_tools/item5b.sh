#!/bin/bash
# item5b.sh : seed scan, the real test. (1) check on a start that is known to be improvable (0632, pair 3 of the win anatomy), (2) four worn live records.
# 4 s per seed, every candidate with 1+ one-step uses (up to 800); any win is fitted and merged at the end.
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; cd $S
python3 -I $S/bw/seedscan.py 4 0632 feed=far_0632 minuse=1 max=800 > $S/bw/seedscan.log 2>&1
python3 -I $S/bw/seedscan.py 4 0900 0483 0239 0551 minuse=1 max=800 >> $S/bw/seedscan.log 2>&1
python3 -I $S/bw/takewin.py $S/bw/kick_wins.txt >> $S/bw/seedscan.log 2>&1
