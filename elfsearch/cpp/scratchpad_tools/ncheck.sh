#!/bin/bash
# ncheck.sh SINCE(HH:MM) : one status report for the night of 28-29 Dec
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; M=$1
date +%H:%M; echo "ready $(python3 -I $S/tools/verify.py $S/live/best.csv | tail -1) submitted $(cat $S/live/last_total) count $(cat $S/live/sub_count_d26)"
python3 -I $S/arms.py '18:21 master start' | sed 's/ends.*wins/wins/;s/^/since 18:21: /' | grep -v wide
python3 -I - "$M" <<'PY'
import re,collections,json,sys
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; M=sys.argv[1]
bd=json.load(open(S+'live/bound.json')); T=open(S+'farm/farm.log').read().split('07:20 starting job server')[-1].splitlines()
day=lambda l: l[:5]<'07:20'      # lines after midnight
w=[json.loads(l) for l in open('/Volumes/pics/kaggle/santa/elfsearch/cpp/wins.jsonl') if l.strip()]
print('last wins:',[(d['id'][-4:],d['old'],d['new'],'%.0fb'%bd[d['id']][3]) for d in w[-10:]])
big=[d for d in w if bd[d['id']][3]>=48]; print('wins on 48+ bit puzzles so far:',[(d['id'][-4:],d['old'],d['new']) for d in big][-12:])
R=collections.defaultdict(list)
for l in T:
    m=re.search(r' run (scored_\d+) (\d+) (end ([+-]\d+)|stopped at (\d+)%, \+([\d.]+)) \[[^\]]*big=',l)
    if m: k=m[1]; g=('56-60 same' if bd[k][3]>=56 else '48-56 mixed' if bd[k][4]>3 else '48-52 same'); R[g].append(int(m[4]) if m[4] else 99)
for g in sorted(R): print('probes',g,len(R[g]),'ended:',sorted(x for x in R[g] if x<99),'stopped early',sum(x==99 for x in R[g]))
print('fit failures (last 5):',[l[:5]+' '+l[10:21]+' '+(re.search(r'record \d+ set \d+ sets \d+ fit \d+ of \d+',l) or [''])[0] for l in T if ' fit ' in l and 'fit 0 of' in l][-5:])
print('errors',sum(' error ' in l for l in T))
d=json.load(open(S+'farm/state.json')); c=collections.Counter()
for v in d['JOBS'].values():
    t=v.get('tag',''); c['big' if 'big=' in t else 'explore' if 'explore=' in t else 'reheat' if 'reheat=' in t else 'long' if v.get('secs',0)>10000 else 'standard']+=1
print('running',dict(c))
PY
curl -s -m 5 "http://127.0.0.1:8766/status?t=$(cat $S/farm/token)"; wc -l < $S/farm/queue.txt; wc -l < $S/farm/stage2.jsonl
grep -hc 'WIN' $S/live/logs/s?.txt | tr '\n' ' '; tail -3 $S/night/chain.log | cut -c1-130
curl -s -m 10 http://127.0.0.1:8766/api | python3 -I -c "
import sys,json
d=json.load(sys.stdin); print('lb',d['lb'])"
echo "loops: autopilot $(pgrep -f '^/bin/bash ./autopilot[6]' | wc -l) tunnel $(pgrep -f 'aws/tunne[l].sh' | wc -l) chain $(pgrep -f 'nightchain[2]' | wc -l) keeper $(pgrep -f 'farmkee[p].sh' | wc -l) pubwatch $(pgrep -f '^/bin/bash ./pubwatc[h]' | wc -l)"
tail -2 $S/night/autopilot.log | cut -c1-150
