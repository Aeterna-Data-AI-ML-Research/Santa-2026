"""mkfar2.py [--go] : bench batch far2 = the far-start test on more puzzles (first batch far: 3 winning runs in 34 against 2 in 52 record-start runs on the same puzzles).
Alternative programs: every program table in poll/ of the last DAYS days (public data, parsed only), the 19 PGKM16 branch tables and our pre-merge record.
Candidate = valid program at most 1 step longer than the live record with different values. share = values of the record the alternative also computes / values of the record.
Arms: far = share under 30 % (up to NF puzzles, least-shared first), mid = share 30-60 % (NM puzzles) for the dose-response. Two standard reheats each, start = the alternative's value set.
Puzzles of batch far are left out. Lines go behind batch fresh, in front of len2."""
import sys,csv,json,glob,os,collections,time
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P,is_valid,feed
csv.field_size_limit(10**9)
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; R=json.load(open(S+'resid.json')); DMAX=3; DAYS=4; NF=60; NM=20
def cls(k):
    p=P[k]; b=[t.bit_length() for t in p.targets]; m=sum(b)/len(b)
    if R[k][1]: return 'eq%d'%(10*round((m+1)/10)-1) if m>30 else 'tiny'
    return 'mix%d'%(10*int(m//10))
def vals(k,prog):
    t=feed(P[k],prog).split(); ns=int(t[2]); nt=int(t[3+ns]); nv=int(t[4+ns+nt]); return set(t[5+ns+nt:5+ns+nt+nv])
B=rd(S+'live/best.csv'); done=set(json.load(open(S+'far_pick.json')))
ok={k for k in B if cls(k) in ('eq39','mix30','mix40','mix50') and len(B[k])>=120 and k not in done}
files=sorted(glob.glob(S+'gh_pgkm/files/*/best.csv'))+[S+'gh_pgkm/best_before_merge.csv']
for f in glob.glob(S+'poll/**/*.csv',recursive=True):
    if os.path.getsize(f)>=200000 and os.path.getmtime(f)>time.time()-86400*DAYS: files.append(f)
print('tables',len(files),'| puzzles eligible',len(ok),flush=True)
alt=collections.defaultdict(dict)
for f in files:
    try:
        for r in csv.reader(open(f,encoding='utf-8-sig',errors='replace')):
            if len(r)>=2 and r[0] in ok and r[1][:1]=='[':
                k=r[0]; n=r[1].count('[')-1
                if not len(B[k])<=n<=len(B[k])+DMAX or r[1] in alt[k]: continue
                alt[k][r[1]]=f
    except Exception: pass
print('puzzles with a candidate text:',sum(1 for k in alt if alt[k]),'| distinct candidate programs:',sum(len(v) for v in alt.values()),flush=True)
best={}
for k in sorted(alt):
    vr=vals(k,B[k]); seen=set()
    for txt,f in alt[k].items():
        try:
            X=json.loads(txt)
            if X==B[k] or not is_valid(P[k],X): continue
            va=vals(k,X)
        except Exception: continue
        key=frozenset(va)
        if key in seen: continue
        seen.add(key); sh=len(vr&va)/max(1,len(vr))
        if k not in best or sh<best[k][0]: best[k]=(sh,len(X)-len(B[k]),X,f.replace(S,'')[:70])
hd=collections.Counter((d,'under 20%' if s<.2 else '20-30%' if s<.3 else '30-60%' if s<.6 else '60%+') for s,d,X,f in best.values()); print('least-shared alternative per puzzle by extra length:',sorted(hd.items()))
h=collections.Counter(('under 10%' if s<.1 else '10-20%' if s<.2 else '20-30%' if s<.3 else '30-60%' if s<.6 else '60%+') for s,d,X,f in best.values()); print('least-shared alternative per puzzle:',sorted(h.items()))
order=sorted(best.items(),key=lambda x:x[1][0]); far=[x for x in order if x[1][0]<.3][:NF]; mid=[x for x in order if .3<=x[1][0]<.6 and x[1][1]<=1][:NM]      # mid arm: at most one step longer, so only the share differs from batch far
for k,(s,d,X,f) in far[:12]: print('  %s %s record %d alternative +%d share %.0f%% from %s'%(k[-4:],cls(k),len(B[k]),d,100*s,f))
print('far',len(far),'mid',len(mid))
if '--go' in sys.argv:
    new=[]
    for arm,L in (('far',far),('mid',mid)):
        for k,(s,d,X,f) in L:
            nm='far2_%s'%k[-4:]; open(S+'farm/feeds/'+nm+'.txt','w').write(feed(P[k],X).strip()+'\n')
            new+=['%s 2200 a40=99 a60=99 hi=0.68 lo=0.25 up=.0375 bench=far2 arm=%s feed=%s b=%d eng=el1'%(k[-4:],arm if arm=='mid' else 'far%d'%d,nm,len(B[k]))]*2
    p=S+'farm/queue.txt'; q=[l for l in open(p).read().split('\n') if l.strip()]
    i=max([j for j,l in enumerate(q) if 'bench=far ' in l or 'bench=pf1' in l or 'bench=f1' in l]+[-1])+1
    out=q[:i]+new+q[i:]; open(p+'.tmp','w').write('\n'.join(out)+'\n'); os.replace(p+'.tmp',p)
    json.dump({k:[s,d,arm,f] for arm,L in (('far',far),('mid',mid)) for k,(s,d,X,f) in L},open(S+'far2_pick.json','w')); print('queued',len(new),'lines at line',i,'of',len(out))
