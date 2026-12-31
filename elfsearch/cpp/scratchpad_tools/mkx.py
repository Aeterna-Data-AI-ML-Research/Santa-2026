"""mkx.py : queue farm tests that start from a given value set at s 0.68 with the growth a standard run has there.
kind=xover: record UNION a second good set (older program or own end set); kind=reheat: the record itself."""
import sys,json,os
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp'); os.chdir('/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; L=S+'live/'
B=rd(L+'best.csv'); O=rd(S+'nb_v94/submission.csv'); E={}
for f in ('ends_kaggle.jsonl','slow_ends.jsonl','ends_mac.jsonl'):
    if os.path.exists(L+f):
        for l in open(L+f):
            try: d=json.loads(l); E.setdefault(d['id'],[]).append((d['n'],d['vals']))
            except Exception: pass
out=[]
for a in sys.argv[1:]:
    kind,i,*h=a.split(':'); HX={'0.5':{'hi':0.5,'up':.011,'secs':1700},'0.9':{'hi':0.9,'up':.076,'secs':2600}}.get(h[0] if h else '',{}); k='scored_'+i; p=P[k]; b=len(B[k]); rec=[x for x in dict.fromkeys(replay(p,B[k])) if x not in p.start_set]; rs=set(rec); tg=set(p.targets)
    if kind=='reheat': out.append({'id':k,'vals':rec,'from':0,'kind':'reheat','a40':99,'a60':99,**HX}); print(k,b,'reheat',len(rec)); continue
    c=[(n,v) for n,v in E.get(k,[]) if n<=b+6]
    if len(O[k])<=b+12 and len(O[k])!=b: c.append((len(O[k]),[x for x in dict.fromkeys(replay(p,O[k])) if x not in p.start_set]))
    c=sorted(((n,len(set(v)-rs-tg),v) for n,v in c if len(set(v)-rs-tg)>=8),key=lambda x:(x[0],-x[1]))
    if not c: print(k,'no second set'); continue
    n2,dif,v2=c[0]; u=rec+[x for x in dict.fromkeys(v2) if x not in rs and x not in p.start_set and 0<x<=p.limit]
    out.append({'id':k,'vals':u,'from':n2-b,'kind':'xover','a40':99,'a60':99}); print(k,b,'xover second',n2,'new values',dif,'union',len(u))
open(S+'farm/stage2.jsonl','a').write(''.join(json.dumps(d)+'\n' for d in out))
