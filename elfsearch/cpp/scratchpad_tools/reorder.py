"""reorder.py : put the exploring list in the order the evidence supports (28 Dec): records of 140-180 steps first (5 hits in 44 puzzles; 0 in 37 outside),
untried before tried, fewest tries first; rotated so that the job server's pointer continues at the new start. Also writes explore_kaggle.txt (64 records for Kaggle)."""
import json,re,collections,sys
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
B=rd(S+'live/best.csv'); own=set(json.loads(l)['id'] for l in open('/Volumes/pics/kaggle/santa/elfsearch/cpp/wins.jsonl') if l.strip())
tries=collections.Counter(m[1] for m in re.finditer(r' run (scored_\d+) \d+ end [+-]\d+ \[[^\]]*(?:explore|reheat)=',open(S+'farm/farm.log').read()))
run=collections.Counter(d['id'] for d in json.load(open(S+'farm/state.json'))['JOBS'].values())
c=[k for k in B if k not in own and 120<=len(B[k])<200]
key=lambda k:(tries[k]+run[k], 0 if 140<=len(B[k])<180 else 1, k)
c.sort(key=key); mid=[k for k in c if 140<=len(B[k])<180]
ex=json.load(open(S+'farm/state.json')).get('ex',0); n=len(c); p=(ex+1)%n; out=[None]*n
for i,k in enumerate(c): out[(p+i)%n]=k
open(S+'farm/explore.txt','w').write('\n'.join(k[-4:] for k in out)+'\n')
kg=sorted(mid,key=lambda k:(-(tries[k]+run[k]),k))[:64]      # Kaggle: the 140-180 records the farm will reach last
open(S+'farm/explore_kaggle.txt','w').write('\n'.join(k[-4:] for k in kg[::-1])+'\n')
print('explore list',n,'| untried',sum(1 for k in c if tries[k]+run[k]==0),'| 140-180:',len(mid),'| pointer',ex,'-> next',out[p][-4:],len(B[out[p]]),'tries',tries[out[p]],'| kaggle',len(kg))
