#!/bin/bash
# after_nb.sh VERSION : submit that notebook version if better, then bring its gains and run log back here
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; $S/tools/submit_nb.sh $1 400
cd /Volumes/pics/kaggle/santa/elfsearch/cpp; D=$S/nb_v$1; [ -s $D/wins.jsonl ] && python3 merge_wins.py $D/wins.jsonl
python3 - $D <<'P'
import json,sys,os,collections
f=sys.argv[1]+'/runs.jsonl'
R=[json.loads(l) for l in open(f)] if os.path.exists(f) else []
S=collections.defaultdict(list)
for k,n,m,hi,lo,t,rb,e in R:
    for key in (('hi',hi),('rb',rb),('len',n//50*50),('secs',t//600*600)): S[key].append(100*(e/n-1))
print('runs',len(R),'closest',sorted((e-n,k,n,hi,rb,t) for k,n,m,hi,lo,t,rb,e in R)[:15])
for k in sorted(S,key=str): x=S[k]; print(k,'n',len(x),'end above best %.2f%%'%(sum(x)/len(x)))
P
