#!/bin/bash
# pubhour.sh UNTIL_EPOCH [SLEEP_SECONDS] : once an hour (or every SLEEP_SECONDS), fetch updated public sources, merge any shorter refereed program into live/best.csv
# (recorded in the changelog as public, so gain.sh does not credit our engine); the autopilot then publishes and submits
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; cd /Volumes/pics/kaggle/santa/elfsearch/cpp
while [ "$(date +%s)" -lt "$1" ]; do
  echo "$(date +%H:%M) poll: $(cd $S && perl -e 'alarm 500; exec @ARGV' python3 -I tools/poll.py 2>&1 | tail -1)"
  (cd $S && nice -n 10 perl -e 'alarm 500; exec @ARGV' python3 -I tools/merge.py $S/merged_hour.csv $S/live/best.csv $S/poll 2>&1 | tail -1)
  python3 - <<'PY'
import json,os,csv,sys
sys.path.insert(0,'.')
from run_vsa import rd,P,is_valid
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
if not os.path.exists(S+'merged_hour.csv'): sys.exit()
M=rd(S+'merged_hour.csv'); cur=rd(S+'live/best.csv')   # re-read now, so an own gain merged meanwhile is kept
new={k:M[k] for k in cur if len(M[k])<len(cur[k]) and is_valid(P[k],M[k])}
if not new: print('no shorter public program'); sys.exit()
for k,v in new.items(): cur[k]=v
n=sum(map(len,cur.values()))
f='notebook/changelog.json'; c=json.load(open(f))
c['scores'].append([__import__('time').strftime('%Y-%m-%d'),n,'merged newer public programs for '+', '.join(sorted(new))])
json.dump(c,open(f+'.tmp','w'),indent=1); os.replace(f+'.tmp',f)
t=S+'live/best.tmp4'
with open(t,'w',newline='') as h: w=csv.writer(h); w.writerow(['id','program']); [w.writerow([i,json.dumps(cur[i],separators=(',',':'))]) for i in P]
os.replace(t,S+'live/best.csv'); open(S+'live/pub_pending','w').write(str(__import__('time').time())); print('merged public:',{k:len(v) for k,v in new.items()},'total',n)
PY
  python3 -I $S/tools/verify.py $S/live/best.csv | tail -1
  sleep ${2:-3600}
done
