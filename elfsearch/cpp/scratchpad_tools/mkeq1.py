"""mkeq1.py [--go] : bench batch eq1 = more reheats from EQUAL-LENGTH programs of another lineage (31 Dec 05:20: such starts with under 40 % shared values won 7 of 30 runs,
record starts on the same puzzles 0 of 24). Asks: (a) does a start that failed twice still pay (4 more runs on it), (b) do a second and third distinct alternative of the
same puzzle pay as well. Per puzzle up to 3 alternatives that share under 60 % with our record and under 80 % with each other; arms a1 (least shared) a2 a3; 4 runs each.
Sources as in mkeq.py (public tables of the last DAYS days, PGKM16 branch tables, our pre-merge file); parsed as data only, every candidate refereed."""
import sys,csv,json,glob,os,collections,time,hashlib
NEW='--new' in sys.argv
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P,is_valid,feed
csv.field_size_limit(10**9)
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; R=json.load(open(S+'resid.json')); DAYS=4; RUNS=4
def cls(k):
    p=P[k]; b=[t.bit_length() for t in p.targets]; m=sum(b)/len(b)
    if R[k][1]: return 'eq%d'%(10*round((m+1)/10)-1) if m>30 else 'tiny'
    return 'mix%d'%(10*int(m//10))
def vals(k,prog):
    t=feed(P[k],prog).split(); ns=int(t[2]); nt=int(t[3+ns]); nv=int(t[4+ns+nt]); return set(t[5+ns+nt:5+ns+nt+nv])
B=rd(S+'live/best.csv')
ok={k for k in B if cls(k) in ('eq39','mix30','mix40','mix50') and len(B[k])>=120}
files=sorted(glob.glob(S+'gh_pgkm/files/*/best.csv'))+[S+'gh_pgkm/best_before_merge.csv']
for f in glob.glob(S+'poll/**/*.csv',recursive=True):
    if os.path.getsize(f)>=200000 and os.path.getmtime(f)>time.time()-86400*DAYS: files.append(f)
alt=collections.defaultdict(dict)
for f in files:
    try:
        for r in csv.reader(open(f,encoding='utf-8-sig',errors='replace')):
            if len(r)>=2 and r[0] in ok and r[1][:1]=='[' and r[1].count('[')-1==len(B[r[0]]) and r[1] not in alt[r[0]]: alt[r[0]][r[1]]=f
    except Exception: pass
pick={}
for k in sorted(alt):
    vr=vals(k,B[k]); seen={frozenset(vr)}; c=[]
    for txt,f in alt[k].items():
        try:
            X=json.loads(txt)
            if len(X)!=len(B[k]) or not is_valid(P[k],X): continue
            va=vals(k,X)
        except Exception: continue
        if frozenset(va) in seen: continue
        seen.add(frozenset(va)); sh=len(vr&va)/max(1,len(vr))
        if sh<.6: c.append((sh,va,X,f.replace(S,'')[:70]))
    c.sort(key=lambda x:x[0]); got=[]
    for sh,va,X,f in c:
        if all(len(va&g[1])/max(1,len(va))<.8 for g in got): got.append((sh,va,X,f))
        if len(got)==3: break
    if got: pick[k]=got
print('tables',len(files),'| puzzles with an equal-length alternative under 60 % share:',len(pick),'| alternatives chosen:',sum(len(v) for v in pick.values()))
for k,g in sorted(pick.items()): print(' ',k[-4:],cls(k),len(B[k]),' '.join('%.0f%%[%s]'%(100*x[0],x[3].split('/')[2][:28] if x[3].startswith('gh_pgkm/files') else x[3][:28]) for x in g))
if '--go' in sys.argv:
    lines=[]
    for k,g in sorted(pick.items(),key=lambda x:x[1][0][0]):
        have={open(x).read().strip() for x in glob.glob(S+'farm/feeds/*_%s*.txt'%k[-4:])}
        for j,(sh,va,X,f) in enumerate(g):
            ft=feed(P[k],X).strip()
            if NEW and ft in have: continue      # --new (called by ghpoll.py after a repository change): only starts that were never queued before
            nm=('eq1_%s_%s'%(k[-4:],hashlib.md5(ft.encode()).hexdigest()[:6])) if NEW else 'eq1_%s_%d'%(k[-4:],j+1); open(S+'farm/feeds/'+nm+'.txt','w').write(ft+'\n')
            lines.append('%s 2200 a40=99 a60=99 hi=0.68 lo=0.25 up=.0375 bench=eq1 arm=%s%d feed=%s b=%d eng=el1'%(k[-4:],'n' if NEW else 'a',j+1,nm,len(B[k])))
    if not lines: print('queued 0 lines (nothing new)'); sys.exit()
    p=S+'farm/queue.txt'; q=[l for l in open(p).read().split('\n') if l.strip()]
    j90=max([j for j,l in enumerate(q) if 'bench=eq0' in l and 'arm=s90' in l]+[-1])+1      # first pass in front; the other passes behind the last s90 line of batch eq0
    out=lines+q[:j90]+lines*(RUNS-1)+q[j90:]; open(p+'.tmp','w').write('\n'.join(out)+'\n'); os.replace(p+'.tmp',p)
    json.dump({k:[[x[0],x[3]] for x in g] for k,g in pick.items()},open(S+('eq1new_pick.json' if NEW else 'eq1_pick.json'),'w')); print('queued',len(lines)*RUNS,'lines:',len(lines),'in front, the rest behind line',j90+len(lines))
