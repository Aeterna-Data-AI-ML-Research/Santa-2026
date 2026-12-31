"""mkeq.py [--go] : bench batch eq0 = reheats that start from an EQUAL-LENGTH program with a different value set (31 Dec 03:30: in batch far the equal-length starts won
4 of about 20 runs, starts one step longer 1 of 56, starts 2-3 steps longer 0 of 80: what works is an unworn start AT record length, like a freshly merged record).
Sources: public tables in poll/ (last DAYS days), the PGKM16 branch tables, our pre-merge file; parsed as data only, every candidate refereed.
Per puzzle the least-shared equal-length alternative; arms by share: s30 (under 30 %), s60 (30-60 %), s90 (60-90 %), s99 (90 %+). Two standard reheats each.
Puzzles already run from an equal-length start (batches far, far2) are left out."""
import sys,csv,json,glob,os,collections,time
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P,is_valid,feed
csv.field_size_limit(10**9)
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; R=json.load(open(S+'resid.json')); DAYS=4
def cls(k):
    p=P[k]; b=[t.bit_length() for t in p.targets]; m=sum(b)/len(b)
    if R[k][1]: return 'eq%d'%(10*round((m+1)/10)-1) if m>30 else 'tiny'
    return 'mix%d'%(10*int(m//10))
def vals(k,prog):
    t=feed(P[k],prog).split(); ns=int(t[2]); nt=int(t[3+ns]); nv=int(t[4+ns+nt]); return set(t[5+ns+nt:5+ns+nt+nv])
B=rd(S+'live/best.csv'); done=set()
for f in ('far_pick.json','far2_pick.json'):
    for k,v in json.load(open(S+f)).items():
        if v[1]==0: done.add(k)
ok={k for k in B if cls(k) in ('eq39','mix30','mix40','mix50') and len(B[k])>=120 and k not in done}
files=sorted(glob.glob(S+'gh_pgkm/files/*/best.csv'))+[S+'gh_pgkm/best_before_merge.csv']
for f in glob.glob(S+'poll/**/*.csv',recursive=True):
    if os.path.getsize(f)>=200000 and os.path.getmtime(f)>time.time()-86400*DAYS: files.append(f)
alt=collections.defaultdict(dict)
for f in files:
    try:
        for r in csv.reader(open(f,encoding='utf-8-sig',errors='replace')):
            if len(r)>=2 and r[0] in ok and r[1][:1]=='[' and r[1].count('[')-1==len(B[r[0]]) and r[1] not in alt[r[0]]: alt[r[0]][r[1]]=f
    except Exception: pass
best={}
for k in sorted(alt):
    vr=vals(k,B[k]); seen={frozenset(vr)}
    for txt,f in alt[k].items():
        try:
            X=json.loads(txt)
            if len(X)!=len(B[k]) or not is_valid(P[k],X): continue
            va=vals(k,X)
        except Exception: continue
        if frozenset(va) in seen: continue
        seen.add(frozenset(va)); sh=len(vr&va)/max(1,len(vr))
        if k not in best or sh<best[k][0]: best[k]=(sh,X,f.replace(S,'')[:70])
arm=lambda s:'s30' if s<.3 else 's60' if s<.6 else 's90' if s<.9 else 's99'
print('tables',len(files),'| eligible puzzles',len(ok),'| with an equal-length program of a different value set:',len(best))
print('by share arm:',sorted(collections.Counter(arm(v[0]) for v in best.values()).items()),'| by class:',sorted(collections.Counter(cls(k) for k in best).items()))
print('by record length:',sorted(collections.Counter(len(B[k])//20*20 for k in best).items()))
if '--go' in sys.argv:
    new=[]; order=sorted(best.items(),key=lambda x:x[1][0]); order=[x for x in order if x[1][0]<.9]+sorted([x for x in order if x[1][0]>=.9],key=lambda x:-len(B[x[0]]))[:20]   # all under 90 % share + the 20 longest of the near-identical ones
    for k,(s,X,f) in order:
        nm='eq0_%s'%k[-4:]; open(S+'farm/feeds/'+nm+'.txt','w').write(feed(P[k],X).strip()+'\n')
        new+=['%s 2200 a40=99 a60=99 hi=0.68 lo=0.25 up=.0375 bench=eq0 arm=%s feed=%s b=%d eng=el1'%(k[-4:],arm(s),nm,len(B[k]))]*2
    new=new[0::2]+new[1::2]      # every puzzle once before any puzzle twice
    p=S+'farm/queue.txt'; q=[l for l in open(p).read().split('\n') if l.strip()]
    i=max([j for j,l in enumerate(q) if 'bench=far' in l or 'bench=pf1' in l or 'bench=f1' in l]+[-1])+1
    out=q[:i]+new+q[i:]; open(p+'.tmp','w').write('\n'.join(out)+'\n'); os.replace(p+'.tmp',p)
    json.dump({k:[s,0,arm(s),f] for k,(s,X,f) in order},open(S+'eq0_pick.json','w')); print('queued',len(new),'lines at line',i,'of',len(out))
