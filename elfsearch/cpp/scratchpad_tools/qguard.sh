#!/bin/bash
# qguard.sh END_EPOCH : every 15 minutes put the bench queue back in record-first order (qorder.py --go), so harvest scripts that add descent lines at the front cannot crowd out record-capable lines
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad
while [ $(date +%s) -lt $1 ]; do sleep 900; cd $S && python3 -I $S/qorder.py --go | tail -2 | tr '\n' ' ' >> $S/night/qguard.log 2>&1; echo >> $S/night/qguard.log; done
