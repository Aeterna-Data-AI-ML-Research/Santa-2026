#!/bin/bash
# round_pre.sh N : plans of Kaggle round N, written when the round starts: mkround.py, then the from-scratch pair of notebooks if the file roundscratch (STDNB SWAPNB) is there
S=/Volumes/pics/kaggle/santa/work; python3 $S/mkround.py $1
[ -s $S/roundscratch ] && { mv -f $S/plan_r$1_[34].json $S/night/ 2>/dev/null; python3 $S/mkround_scratch.py $1 $(cat $S/roundscratch); }
exit 0
