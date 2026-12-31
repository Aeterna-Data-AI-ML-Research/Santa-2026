#!/bin/bash
# item5c.sh : (1) seed scan (2+ uses, 4 s per seed) on the ten most recently improved live records: direct test for wins on fresh records;
# (2) does the share of seeds that are absorbed at no cost tell improvable programs from worn ones? 60 sampled seeds (1+ uses) on 12 programs that were later improved and 12 worn records.
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; cd $S
python3 -I $S/bw/seedscan.py 4 $(cat $S/bw/fresh_ids.txt) minuse=2 max=400 > $S/bw/seedfresh.log 2>&1
python3 -I $S/bw/takewin.py $S/bw/kick_wins.txt >> $S/bw/seedfresh.log 2>&1
BEST=$S/bw/soft_best.csv python3 -I $S/bw/seedscan.py 4 $(cat $S/bw/soft_ids.txt) minuse=1 max=900 sample=60 > $S/bw/seedsoft.log 2>&1
