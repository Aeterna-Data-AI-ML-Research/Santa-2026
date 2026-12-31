#!/bin/bash
# item5.sh : the two kick variants, one after the other: (1) seed test on the 13 exact wins, (2) ban kick with a cool restart (0.40) on six records; any win is fitted and merged
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; cd $S
python3 -I $S/bw/seedtest.py 8 20 4 > $S/bw/seedtest.log 2>&1
python3 -I $S/bw/kickrun.py 300 cold0:0.40:0:0:0,cold2:0.40:2:2:2:1,cold4:0.40:4:2:2:1,cold8:0.40:8:2:2:1 0346 0660 0161 0531 0734 0173 par=3 > $S/bw/cold300.log 2>&1
python3 -I $S/bw/takewin.py $S/bw/kick_wins.txt >> $S/bw/cold300.log 2>&1
