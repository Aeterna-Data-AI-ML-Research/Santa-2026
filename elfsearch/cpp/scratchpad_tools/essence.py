"""essence.py [MAXPAIRS] : how small is the ESSENTIAL change of a win? Exact pairs only: a bench run that started from a feed file (start set A) and ended shorter
(sets W in live/farm_ID_SEED.txt). The walk also changes values for no reason, so the raw difference overstates the change. Here W is moved back towards A by
one-for-one swaps (put a value of A back, drop a value that is not in A) as long as the set stays a valid program of the same size. What is left is an upper
bound on the smallest change that makes the start one value shorter."""
import sys,json,re,os,random,time,statistics
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import P
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; MAXP=int(sys.argv[1]) if len(sys.argv)>1 else 12
def fv(path):
    t=open(path).read().split(); ns=int(t[2]); nt=int(t[3+ns]); nv=int(t[4+ns+nt]); return set(int(x) for x in t[5+ns+nt:5+ns+nt+nv])
def valid(V,st,L):
    D=set(st); todo=set(V)-D
    while todo:
        got=[]
        for v in todo:
            for a in D:
                if (v-a) in D or (a-v) in D or (v+a) in D or (v%a==0 and v//a in D) or (a*v<=L and a*v in D) or (a%v==0 and a//v in D): got.append(v); break
        if not got: return False
        D.update(got); todo.difference_update(got)
    return True
pairs=[]
for l in open(S+'farm/farm.log',errors='replace'):
    if ' run ' not in l[:12] or 'feed=' not in l or ' WEAK' in l: continue
    m=re.search(r' end -(\d+)',l); f=re.search(r'feed=([\w-]+)',l); sd=re.search(r'seed (\d+)',l)
    if not (m and f and sd): continue
    k=l.split()[2]; fp=S+'farm/feeds/'+f.group(1)+'.txt'; wp=S+'live/farm_%s_%s.txt'%(k,sd.group(1))
    if os.path.exists(fp) and os.path.exists(wp): pairs.append((k,fp,wp,l[:5],f.group(1)))
print('exact pairs (start file + winning sets):',len(pairs),flush=True)
random.seed(1); out=[]
for k,fp,wp,hh,fn in pairs[:MAXP]:
    p=P[k]; st=set(p.start_set); L=p.limit; A=fv(fp)-st; t0=time.time()
    Ws=[set(int(x) for x in l.split()[3:])-st for l in open(wp) if l[:2]=='V ']
    Ws=[w for w in Ws if len(w)<len(A)]
    if not Ws: continue
    n=min(len(w) for w in Ws); Ws=[w for w in Ws if len(w)==n]; W=min(Ws,key=lambda w:len(w-A))
    if not valid(A,st,L) or not valid(W,st,L): print(k,'validity check disagrees, skipped'); continue
    raw=(len(A-W),len(W-A)); H=set(W); ch=True
    while ch:
        ch=False; back=list(A-H); random.shuffle(back)
        for a in back:
            for h in sorted(H-A,key=lambda x:random.random()):
                T=(H|{a})-{h}
                if valid(T,st,L): H=T; ch=True; break
    ess=(len(A-H),len(H-A)); tg=set(p.targets)
    out.append((k,len(A),n,raw,ess)); print('%s %s start %d -> %d | raw change: %d out, %d in | after moving back: %d out, %d in | targets among the values out: 0 (targets stay) | %.0f s'%(k[-4:],fn[:14],len(A),n,raw[0],raw[1],ess[0],ess[1],time.time()-t0),flush=True)
    json.dump([[o[0],o[1],o[2],o[3],o[4]] for o in out],open(S+'essence.json','w'))
if out: print('pairs %d | raw out: median %d | essential out: median %d, min %d, max %d'%(len(out),statistics.median(o[3][0] for o in out),statistics.median(o[4][0] for o in out),min(o[4][0] for o in out),max(o[4][0] for o in out)))
