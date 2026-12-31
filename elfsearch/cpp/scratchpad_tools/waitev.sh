#!/bin/bash
# waitev.sh : wait until the running Kaggle round prints its first run lines with the step count (ev), then show speed per notebook
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad
for i in $(seq 1 60); do
  n=$(cat $S/live/logs/s[1-4].txt 2>/dev/null | grep -c ' ev [0-9]')
  [ "$n" -ge 8 ] && break
  sleep 60
done
date '+%H:%M'
python3 -I - <<'PY'
import re,glob
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
for f in sorted(glob.glob(S+'live/logs/s[1-4].txt')):
    for m in re.finditer(r'run (scored_\d+) (\d+) .*?unit (\d+) .*?min (\d+) ev (\d+) wall (\d+)',open(f,errors='replace').read()):
        k,b,u,e,ev,w=m.groups(); print(f[-6:-4],k,'record',b,'end',e,'cpu s about',int(u)*20*0.97,'wall',w,'steps',ev,'steps per cpu s %.0f'%(int(ev)/(int(u)*20*0.97)),'per wall s %.0f'%(int(ev)/int(w)))
PY
