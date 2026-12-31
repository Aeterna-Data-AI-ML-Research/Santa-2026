#!/bin/bash
# small.sh : results so far of the from-scratch test on small-number mixed puzzles (farm.log lines tagged small=)
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad
date +%H:%M; echo "queue left $(wc -l < $S/farm/queue.txt)"
python3 -I - <<'PY'
import re,json,time
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
L=[l for l in open(S+'farm/farm.log') if 'small=' in l and ' run ' in l]
ends=[];stop=0;h=0;wins=[]
for l in L:
    m=re.search(r' run (scored_\d+) (\d+) (end ([+-]\d+)|stopped at (\d+)%, \+([\d.]+)) \[.*?small=([+-]\d+).*?wall (\d+)',l)
    if not m: continue
    h+=int(m[8])/3600
    if m[4]: ends.append(int(m[4])); 
    else: stop+=1
    if m[4] and int(m[4])<0: wins.append((m[1][-4:],int(m[2]),int(m[4]),'gap'+m[7]))
print('finished',len(ends)+stop,'CPU h %.1f'%h,'stopped early',stop,'ends',sorted(ends),'wins',wins)
d=json.load(open(S+'farm/state.json')); t=time.time()
r=[(v['id'][-4:],v['name'][:3],v.get('pct'),v.get('above')) for v in d['JOBS'].values() if 'small=' in v.get('tag','')]
print('running',len(r),r[:40])
PY
grep "kaggle win" $S/farm/farm.log | tail -4 | cut -c1-40,100-200
