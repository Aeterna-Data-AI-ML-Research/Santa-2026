"""gapdist.py : how far is the better program from the old one? For each old program and the NEXT shorter program we had of that puzzle, and for old -> today's record: share of the old helper values that the better one no longer uses"""
import json,sys,collections,statistics as st
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P,replay
S='/Volumes/pics/kaggle/santa/work/'; B=rd(S+'live/best.csv'); G=json.load(open(S+'oldprogs.json')); R=json.load(open(S+'resid.json'))
own=collections.defaultdict(set)
for f in ('wins.jsonl','fit_wins.jsonl'):
    for l in open('/Volumes/pics/kaggle/santa/elfsearch/cpp/'+f): d=json.loads(l); own[d['id']].add(d['new'])
def cls(k):
    b=[t.bit_length() for t in P[k].targets]; m=sum(b)/len(b); return ('eq%d'%(10*round((m+1)/10)-1) if m>30 else 'tiny') if R[k][1] else 'mix%d'%(10*int(m//10))
def hv(k,p): return {x for x in replay(P[k],p) if x not in P[k].start_set and x not in P[k].targets}
rows=[]
for k,v in G.items():
    c=sorted([(int(L),p) for L,p in v.items()]+[(len(B[k]),B[k])],key=lambda x:x[0]); H=[(L,hv(k,p)) for L,p in c]
    for i in range(1,len(H)): rows.append((k,cls(k),H[i][0],H[i][0]-H[i-1][0],len(H[i][1]-H[i-1][1])/max(1,len(H[i][1])),H[i-1][0] in own[k]))
def q(v): v=sorted(v); return 'median %2.0f %%, quarter below %2.0f %%, quarter above %2.0f %%'%(100*st.median(v),100*v[len(v)//4],100*v[3*len(v)//4])
T=('eq39','mix30','mix40')
for nm,f in (('our own engine, classes we win in',lambda r:r[5] and r[1] in T and r[2]>=120),('other engines (public), same classes',lambda r:not r[5] and r[1] in T and r[2]>=120),('other engines, other classes 120+',lambda r:not r[5] and r[1] not in T and r[2]>=120)):
    x=[r for r in rows if f(r)]
    if x: d=[r[4] for r in x]; print('%-38s steps %3d | helper values replaced: %s | under 15 %%: %2.0f %%, under 30 %%: %2.0f %%, over 60 %%: %2.0f %%'%(nm,len(x),q(d),100*sum(y<.15 for y in d)/len(d),100*sum(y<.3 for y in d)/len(d),100*sum(y>.6 for y in d)/len(d)))
json.dump([(r[0],r[2],r[3],r[4],r[5]) for r in rows],open(S+'gapdist.json','w'))
