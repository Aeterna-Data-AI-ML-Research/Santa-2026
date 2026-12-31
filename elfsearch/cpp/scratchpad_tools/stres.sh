#!/bin/bash
# stres.sh : staged-solve results from farm.log (tags st1= / st2=): stage 1 against the record's own small part, stage 2 = whole program against the record
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad
date +%H:%M; python3 -I - <<'PY'
import re,collections,json
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
A=collections.defaultdict(list); B2=collections.defaultdict(list)
for l in open(S+'farm/farm.log'):
    m=re.search(r' run (scored_\d+) (\d+) (end ([+-]\d+)|stopped[^\[]*)\s*\[(.*?)\] seed',l)
    if not m: continue
    t=m[5]; st='STRONG' if m[1][-4:] in ('0335','0386','0571','0670','0849') else 'other'
    c=re.search(r'st([12])=(\d+)',t)
    if c and m[4] is not None: (A if c[1]=='1' else B2)[st].append((m[1][-4:],int(c[2]),int(m[4]),int(m[2])))
for st in ('STRONG','other'):
    x=A[st]; y=B2[st]
    print('%-6s stage 1: %2d runs, against the record\'s small part: mean %+.1f %s'%(st,len(x),sum(r[2] for r in x)/max(1,len(x)),sorted(collections.Counter(r[2] for r in x).items())))
    print('%-6s stage 2: %2d runs, WHOLE PROGRAM against the record: mean %+.1f | %s'%(st,len(y),sum(r[2] for r in y)/max(1,len(y)),sorted((r[0],'cut %d'%r[1],r[2]) for r in y)))
PY
echo "queue $(wc -l < $S/farm/queue.txt) errors $(grep -c ' error ' $S/farm/farm.log)"; grep " fit " $S/farm/farm.log | tail -3 | cut -c1-200
