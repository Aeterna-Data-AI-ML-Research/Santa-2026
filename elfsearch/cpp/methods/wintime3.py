"""wintime.py : at what share of a reheat did the first shorter set appear? From the time-stamped Kaggle logs (a PROGRAM / WAT line between start and end of its run)"""
import re,glob,json,collections
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
def lines(f):
    t=open(f,errors='replace').read()
    try: J=json.loads(t)
    except Exception:
        J=[]
        for l in t.split('\n'):
            l=l.strip().lstrip('[,').rstrip(',]')
            try: J.append(json.loads(l))
            except Exception: pass
    return [(d.get('time',0),x) for d in J if isinstance(d,dict) for x in d.get('data','').split('\n') if x]
rows=[]; runs=collections.defaultdict(list); nr=0; NB=collections.Counter(); files=0
for f in sorted(glob.glob(S+'r[0-9]*logs/s*.txt'),key=lambda f:int(re.search(r'r(\d+)logs',f)[1])):
    L=lines(f); files+=bool(L); P=collections.defaultdict(list)
    for t,x in L:
        m=re.search(r'PROGRAM[^{]*(\{.*)',x) 
        if m:
            i=re.search(r'scored_\d+',x); n=re.search(r'"(?:n|len|new)": ?(\d+)',x); P[i[0]].append((t,x[:120]))
        m=re.match(r'runf? (scored_\d+) (\d+) slow.*start (\d+) .*hi ([\d.]+) lengths \[(\d+)\] min (\d+).*wall (\d+)',x)
        if m and float(m[4])<=.75 and int(m[7])>900:
            nr+=1; NB[int(re.search(r'r(\d+)logs',f)[1]),int(re.search(r's(\d)\.txt',f)[1])]+=1; runs[m[1],int(m[2])].append((int(re.search(r'r(\d+)logs',f)[1]),t)); k=m[1]; b=int(m[2]); w=int(m[7]); 
            h=[a for a in P[k] if t-w-5<=a[0]<=t+5]
            if h: rows.append((int(re.search(r'r(\d+)logs',f)[1]),k,b,int(m[6]),h[0][0],(h[0][0]-(t-w))/w,w,t,int(re.search(r's(\d)\.txt',f)[1])))

best={}
for r in rows:      # one win = one puzzle + moment; the run that made it is the one that ended lowest
    q=(r[1],round(r[4])); 
    if q not in best or r[3]<best[q][3]: best[q]=r
W=sorted(best.values()); print('reheats',nr,'separate wins',len(W))
def prior(r): return sum(1 for a in runs[r[1],r[2]] if (a[0],a[1])<(r[0],r[7]-r[6]+1))
for nm,f in (('all',lambda r:1),('first run at that length',lambda r:prior(r)==0),('later runs',lambda r:prior(r)>0)):
    x=[r[5] for r in W if f(r)]; H=collections.Counter(min(9,int(v*10)) for v in x); print('%-26s'%nm,len(x),[H[i] for i in range(10)])
n1=sum(1 for v in runs.values()); print('first runs',n1,'later runs',nr-n1)
for nm,f in (('rounds up to 33',lambda r:r[0]<=33),('rounds 34-37',lambda r:33<r[0]<=37),('rounds 38 on',lambda r:r[0]>37),('records 120-149',lambda r:r[2]<150),('records 150 and more',lambda r:r[2]>=150)):
    x=[r[5] for r in W if f(r)]; H=collections.Counter(min(9,int(v*10)) for v in x); print('%-26s'%nm,len(x),[H[i] for i in range(10)],'first 40 %%: %d'%sum(H[i] for i in range(4)))
# all steps, not only first hits: every new lowest length with its moment

import os
desc=set()
for (r,q),n in NB.items():
    f=S+'plan_r%d_%d.json'%(r,q)
    if os.path.exists(f) and json.load(open(f)).get('starts'): desc.add((r,q))
print('descent notebooks',sorted(desc),'runs there',sum(NB[x] for x in desc))
for nm,g in (('descent',lambda r:(r[0],r[8]) in desc),('true records',lambda r:(r[0],r[8]) not in desc),('true, later runs',lambda r:(r[0],r[8]) not in desc and prior(r)>0),('true, first runs',lambda r:(r[0],r[8]) not in desc and prior(r)==0)):
    x=[r[5] for r in W if g(r)]; H=collections.Counter(min(9,int(v*10)) for v in x); print('%-20s'%nm,len(x),[H[i] for i in range(10)],'first 40 %%: %d'%sum(H[i] for i in range(4)))
