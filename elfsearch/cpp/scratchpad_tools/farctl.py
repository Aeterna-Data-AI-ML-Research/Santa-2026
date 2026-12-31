"""farctl.py : control for bench batch far = record-start standard reheats (rec=1, no feed, 2,200 s) at home on the same puzzles, from farm.log; and wins since the PGKM16 merge by source."""
import re,json,sys,collections
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; pick=json.load(open(S+'far_pick.json')); m=json.load(open(S+'gh_pgkm/merged.json')); B=rd(S+'live/best.csv')
ctl=[0,0]; far=collections.defaultdict(lambda:[0,0]); allrec=[0,0]
for l in open(S+'farm/farm.log',errors='replace'):
    r=re.match(r'\d\d:\d\d run (scored_\d+) (\d+) end ([+-]\d+) \[([^\]]*)\]',l)
    if not r: continue
    k,L,e,o=r.group(1),int(r.group(2)),int(r.group(3)),r.group(4)
    if 'bench=far' in o: far[k][0]+=1; far[k][1]+=e<0; continue
    if 'rec=1' in o and 'feed=' not in o and 'up=.0375' in o and 'env=' not in o and ' wall 2' in l:
        if k in pick: ctl[0]+=1; ctl[1]+=e<0
print('far-start runs: %d on %d puzzles, winning runs %d, puzzles improved %d'%(sum(v[0] for v in far.values()),len(far),sum(v[1] for v in far.values()),sum(v[1]>0 for v in far.values())))
print('control, record-start standard reheats on the same 38 puzzles (all of the bench history): runs %d, winning runs %d (%.1f%%)'%(ctl[0],ctl[1],100*ctl[1]/max(1,ctl[0])))
W=[json.loads(l) for l in open('/Volumes/pics/kaggle/santa/elfsearch/cpp/wins.jsonl') if l.strip()]
i=max(j for j,w in enumerate(W) if w['id']=='scored_0010' and w['new']==166)
for w in W[i+1:]: print('  own win %s %d -> %d | repository record: %s | far-start puzzle: %s'%(w['id'][-4:],w['old'],w['new'],'yes' if w['id'] in m else 'no','yes' if w['id'] in pick else 'no'))
