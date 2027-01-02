#!/bin/bash
# round_pre.sh N : plans of Kaggle round N, written when the round starts: mkround.py, then a pair of notebooks for a test: file roundpair = "SCRIPT STDNB NEWNB [options]", SCRIPT = mkround_scratch.py or mkround_hot.py
S=/Volumes/pics/kaggle/santa/work; python3 $S/mkround.py $1
[ -s $S/roundpair ] && { set -- $1 $(cat $S/roundpair); n=$1; s=$2; shift 2; mv -f $S/plan_r${n}_[34].json $S/night/ 2>/dev/null; python3 $S/$s $n "$@"; }
exit 0
