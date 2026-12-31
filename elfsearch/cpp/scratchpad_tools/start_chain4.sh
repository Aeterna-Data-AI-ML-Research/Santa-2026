#!/bin/bash
# start_chain4.sh : starts daychain4.sh once round 32 has been pushed (the round-32 starter has exited)
cd /Volumes/pics/kaggle/santa/elfsearch/cpp; S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad
while pgrep -f "nextr_c.sh 32 87" >/dev/null; do sleep 30; done; sleep 180
echo "$(date +%H:%M) day chain 4 starts (rounds 33-36, four notebooks each)" >> $S/night/chain.log
exec ./daychain4.sh >> $S/night/chain.log 2>&1
