#!/bin/bash
# lnsres.sh : results of the partial re-solve jobs (farm.log lines tagged lns=), by mode
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad
date +%H:%M; python3 -I - <<'PY'
import re,collections
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
A=collections.defaultdict(list)
for l in open(S+'farm/farm.log'):
    m=re.search(r' run (scored_\d+) (\d+) end ([+-]\d+) \[.*?lns=(\w+:\d+).*?\] seed \d+ wall (\d+) (\S+:)(\S+)',l)
    if m: A[m[4]].append((int(m[3]),int(m[2]),m[1][-4:],int(m[5]),float(m[7])-int(m[2])))
for k,x in sorted(A.items()):
    print('%-8s runs %3d  CPU h %4.1f  mean cone %3.0f  melt at s 4.2: %+5.1f  ends %s  gains %s'%(k,len(x),sum(r[3] for r in x)/3600,sum(r[1] for r in x)/len(x),sum(r[4] for r in x)/len(x),dict(sorted(collections.Counter(r[0] for r in x).items())),[(r[2],r[0]) for r in x if r[0]<0]))
PY
grep " fit " $S/farm/farm.log | tail -5 | cut -c1-210; echo "errors $(grep -c ' error ' $S/farm/farm.log) queue $(wc -l < $S/farm/queue.txt)"
