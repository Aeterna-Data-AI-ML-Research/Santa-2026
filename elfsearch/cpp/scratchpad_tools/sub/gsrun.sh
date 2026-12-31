#!/bin/bash
# gsrun.sh ID SEED OUT 'VAR=val ..' : one 600-s yardstick run (tail:18) with generator statistics
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad
cd /Volumes/pics/kaggle/santa/elfsearch/cpp
python3 -c "
import lns,sys
from run_vsa import P
k='scored_$1'; line,m=lns.make(k,18,'tail',$2); n=m['cone']+m['keep']+len(P[k].starts)+60
open('$S/sub/gs_feed.txt','w').write(line+'\n'); print(4 if n<=256 else 5, m['cone'])" > $S/sub/gs_meta.txt
read W CONE < $S/sub/gs_meta.txt
env VSA_NM=600 VSA_STAGE=1 VSA_UP=.6 VSA_PW=2 VSA_RL=0 VSA_TR=1 VSA_GS=1 $4 nice -n 10 $S/sub/vgs$W 600 $(( $2 * 100 + 7 )) 5.0 0.25 .8 $CONE 10 0 < $S/sub/gs_feed.txt | grep -E "^(GS|E|DP|DW|DQ) " | cut -c1-200 > $3
echo "cone $CONE" >> $3
