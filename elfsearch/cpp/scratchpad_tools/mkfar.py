"""mkfar.py [--go N] : bench batch 'far' = reheats that start from ANOTHER program of about record length instead of the record (lead from the PGKM16 log:
starts sharing under 10 % of their values with the record won 8 of 32, closer starts 0 of 9). Alternative programs: the 19 branch tables of that repository
(scratchpad gh_pgkm/files, data only) plus our record before the merge. A candidate = valid program at most DMAX steps longer than the live record.
share = values of the record that the alternative also computes / values of the record. Dry run prints the candidates; --go N writes feeds and queues the N least-shared."""
import sys,csv,json,glob,os,collections
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P,is_valid,feed
csv.field_size_limit(10**9)
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; R=json.load(open(S+'resid.json')); DMAX=1
def cls(k):
    p=P[k]; b=[t.bit_length() for t in p.targets]; m=sum(b)/len(b)
    if R[k][1]: return 'eq%d'%(10*round((m+1)/10)-1) if m>30 else 'tiny'
    return 'mix%d'%(10*int(m//10))
def vals(k,prog):
    t=feed(P[k],prog).split(); ns=int(t[2]); nt=int(t[3+ns]); nv=int(t[4+ns+nt]); return set(t[5+ns+nt:5+ns+nt+nv])
B=rd(S+'live/best.csv'); alt=collections.defaultdict(dict)
for f in sorted(glob.glob(S+'gh_pgkm/files/*/best.csv'))+[S+'gh_pgkm/best_before_merge.csv']:
    if os.path.getsize(f)<100000: continue
    for r in csv.reader(open(f,encoding='utf-8-sig',errors='replace')):
        if len(r)>=2 and r[0] in B and r[1][:1]=='[':
            k=r[0]
            if cls(k) not in ('eq39','mix30','mix40','mix50') or len(B[k])<120: continue
            try: X=json.loads(r[1])
            except Exception: continue
            if len(B[k])<=len(X)<=len(B[k])+DMAX and X!=B[k]: alt[k][json.dumps(X,separators=(',',':'))]=X
C=[]
for k in sorted(alt):
    vr=vals(k,B[k])
    for key,X in alt[k].items():
        try:
            if not is_valid(P[k],X): continue
            va=vals(k,X)
        except Exception: continue
        C.append((len(vr&va)/max(1,len(vr)),k,len(X)-len(B[k]),X))
C.sort(key=lambda x:x[0]); best={}
for sh,k,d,X in C:
    if k not in best: best[k]=(sh,d,X)
print('puzzles with an alternative program within +%d steps: %d'%(DMAX,len(best)))
h=collections.Counter(('under 10%' if s<.1 else '10-30%' if s<.3 else '30-60%' if s<.6 else '60-90%' if s<.9 else '90%+') for s,d,X in best.values()); print('least-shared alternative per puzzle:',dict(h))
far=sorted(best.items(),key=lambda x:x[1][0])
for k,(s,d,X) in far[:40]: print('  %s %s record %d alternative +%d share %.0f%%'%(k[-4:],cls(k),len(B[k]),d,100*s))
if '--go' in sys.argv:
    n=int(sys.argv[sys.argv.index('--go')+1]); pick=[x for x in far if x[1][0]<0.3][:n]; new=[]
    os.makedirs(S+'farm/feeds',exist_ok=True)
    for k,(s,d,X) in pick:
        nm='far_%s'%k[-4:]; open(S+'farm/feeds/'+nm+'.txt','w').write(feed(P[k],X).strip()+'\n')
        new+=['%s 2200 a40=99 a60=99 hi=0.68 lo=0.25 up=.0375 bench=far arm=far feed=%s b=%d eng=el1'%(k[-4:],nm,len(B[k]))]*2
        # no new control arm: the control is the history of record-start runs on the same puzzles (yield5.py)
    p=S+'farm/queue.txt'; q=[l for l in open(p).read().split('\n') if l.strip()]
    i=max([j for j,l in enumerate(q) if 'bench=len ' in l or 'bench=pf1' in l or 'bench=f1' in l]+[-1])+1
    out=q[:i]+new+q[i:]; open(p+'.tmp','w').write('\n'.join(out)+'\n'); os.replace(p+'.tmp',p)
    json.dump({k:[s,d] for k,(s,d,X) in pick},open(S+'far_pick.json','w')); print('queued',len(new),'lines for',len(pick),'puzzles at line',i)
