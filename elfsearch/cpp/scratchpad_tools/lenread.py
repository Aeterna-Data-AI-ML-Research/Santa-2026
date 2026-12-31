"""lenread.py N [N2 ...] : read the paired run-length test of Kaggle round(s) N: notebooks 1+2 = one double-length run per record, 3+4 = two standard runs per record (lentest_rN.json)."""
import sys,re,json,collections,os
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
tot=collections.defaultdict(lambda:[0,0,0,0,0.0,[],0,0])   # arm -> first runs, wins, steps, puzzles improved, CPU h, ev per s, follow-up runs, follow-up steps
for N in sys.argv[1:]:
    if not os.path.exists(S+'lentest_r%s.json'%N): print('round',N,'was not a length test'); continue
    for arm,nbs in (('long (1 x double)','12'),('standard (2 x)','34')):
        best={}; t=tot[arm]
        for q in nbs:
            f=S+'r%slogs/s%s.txt'%(N,q)
            if not os.path.exists(f): print('  missing',f); continue
            for m in re.finditer(r'\b(runf?) (scored_\d+) (\d+) slow[^\n]*?lengths \[(\d+)\] min \d+(?: ev (\d+))? wall (\d+)',open(f,errors='replace').read()):
                fu=m.group(1)=='runf'; k=m.group(2); b=int(m.group(3)); e=int(m.group(4)); w=int(m.group(6)); t[4]+=w/3600.
                if m.group(5) and int(m.group(5)): t[5].append(int(m.group(5))/max(w,1))
                if fu: t[6]+=1; t[7]+=max(0,b-e)
                else:
                    t[0]+=1; best.setdefault(k,[b,b]); best[k][1]=min(best[k][1],e)
                    if e<b: t[1]+=1
        t[2]+=sum(b-e for b,e in best.values()); t[3]+=sum(1 for b,e in best.values() if e<b)
for arm,t in tot.items():
    sp=sorted(t[5])[len(t[5])//2] if t[5] else 0
    print('%-18s first runs %3d  winning runs %2d  records improved %2d  steps %2d  | follow-up runs %2d, steps %2d | CPU h %5.1f  steps per 100 CPU h %5.1f | median speed %6.0f search steps per second'%(arm,t[0],t[1],t[3],t[2],t[6],t[7],t[4],100*(t[2]+t[7])/max(t[4],1e-9),sp))
