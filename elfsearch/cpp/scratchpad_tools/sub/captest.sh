#!/bin/bash
# captest.sh : paired test of the small-value cap (VSA_SCAP) on three puzzles, from scratch from the OLD records, 1500 CPU s each; then restart the local farm worker
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; cd $S/sub; export VSA_NM=600 VSA_STAGE=1 VSA_UP=.6 VSA_PW=2 VSA_RL=0 VSA_TR=1
run() { nice -n 10 ./vscap4 1500 $3 5.0 0.25 .8 $4 10 0 < $1.scr > $1.$2.out 2>&1; }
(VSA_SCAP=40 run 0670 cap 5 160) & (VSA_SCAP=44 run 0849 cap 5 174) & (VSA_SCAP=40 run 0335 cap 5 171) & wait
(run 0670 free 5 160) & (run 0849 free 5 174) & (run 0335 free 5 171) & wait
cd /Volumes/pics/kaggle/santa/elfsearch/cpp && TOKEN=$(cat $S/farm/token) MASTER=http://127.0.0.1:8766 NAME=this-mac SLOTS=1 nohup python3 farmworker_local.py >> "/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/farm/localworker.log" 2>&1 &
sleep 2; date +%H:%M; for f in 0670 0849 0335; do for m in cap free; do echo "$f $m: $(grep '^E ' $S/sub/$f.$m.out | cut -c1-60) | $(grep '^TR' $S/sub/$f.$m.out | tail -1 | cut -c1-70)"; done; done
