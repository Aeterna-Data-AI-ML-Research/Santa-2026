"""indep.py : our own independent programs at (or near) record length: every saved end set that shares few helper values with the live record"""
import sys,re,json,glob,collections
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import P,rd,replay
S='/Volumes/pics/kaggle/santa/work/'; B=rd(S+'live/best.csv'); R={}
def rec(k):
    if k not in R: p=P[k]; R[k]=set(replay(p,B[k]))-set(p.start_set)-set(p.targets)
    return R[k]
out={}
def add(src,k,vals):
    if k not in B: return
    p=P[k]; v=[x for x in dict.fromkeys(vals) if x not in p.start_set]
    if not set(p.targets)-set(p.start_set)<=set(v): return
    d=len(v)-len(B[k]); h=set(v)-set(p.targets); sh=len(h&rec(k))/max(1,len(rec(k)))
    if d<=3 and sh<.6: out[(k,frozenset(v))]=(d,round(sh,2),src,v)
for f in glob.glob(S+'r4*logs/s*.txt')+glob.glob(S+'r3*logs/s*.txt'):
    t=open(f,errors='replace').read().replace('\\"','"')
    for m in re.finditer(r'END_SET (\{"id".*?\})',t):
        try: o=json.loads(m[1]); add(f[len(S):],o['id'],o['vals'])
        except Exception: pass
for f in glob.glob(S+'live/*ends*.jsonl')+[S+'farm/ends0.jsonl']:
    for l in open(f,errors='replace'):
        try: o=json.loads(l)
        except Exception: continue
        if isinstance(o.get('vals'),list): add(f[len(S):]+' '+(re.search(r'bench=\w+ |arm=\w+',str(o.get('tag'))) or [''])[0],o['id'],o['vals'])
if __name__=='__main__':
    for (k,_),(d,sh,src,v) in sorted(out.items(),key=lambda x:(x[1][0],x[1][1])): print('%s record %d end %+d shared %.2f %s'%(k,len(B[k]),d,sh,src)) if d<=1 else None
    print(collections.Counter(x[0] for x in out.values()))
