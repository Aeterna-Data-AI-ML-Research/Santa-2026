"""qorder.py [--go] : keep the bench queue record-capable and ranked by measured yield. Every line gets the expected win rate of its run:
record-start lines (rec=1) the rate of their puzzle from prio.json (prio.py: class, earlier wins, tries at the current length); equal-length starts of another
lineage 5 % when they share under 60 % of the values (arms s30 s60 far mid bank n1), else 0.5 %. Highest rate first, order kept inside equal rates; descent lines
(bench=dz without arm=eq) are dealt in as every 4th line. Rule (user, 29 and 31 Dec, 1 Jan): about three slots in four must be able to produce a record."""
import os,sys,re,json
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; p=S+'farm/queue.txt'; q=[l for l in open(p).read().split('\n') if l.strip()]
PR=json.load(open(S+'prio.json')) if os.path.exists(S+'prio.json') else {}
slow=lambda l:('bench=dz' in l and 'arm=eq' not in l) or 'bench=gr1 ' in l      # gr1 (1 Jan): from-nothing runs, research share
def rate(l):
    k='scored_'+l.split()[0][-4:]; a=re.search(r'arm=(\w+)',l); a=a.group(1) if a else ''
    if 'bench=gap2 ' in l: return .025      # 1 Jan 21:00: 0 wins in the first 35 runs (.06 before): behind the records with a better measured rate
    if 'bench=f2 ' in l or ('bench=eq1' in l and a=='n1') or 'bench=ex1 ' in l or 'bench=gh1 ' in l: return .09      # new programs from another engine: first standard runs won 4 of 45 (Kaggle round 35)
    if 'feed=' in l: return .05 if a in ('s30','s60','far','mid','bank','n1','eq') else .005
    r=PR.get(k,.02)
    return r*(.5 if 'bench=h1' in l else 1)      # hot 1.2 runs were never better than standard
A=[l for l in q if not slow(l)]; Dz=sorted([l for l in q if slow(l)],key=lambda l:'bench=gr1 ' not in l); A=[l for _,_,l in sorted((-rate(l),i,l) for i,l in enumerate(A))]
out=[]; i=j=0
while i<len(A) or j<len(Dz):
    for _ in range(3):
        if i<len(A): out.append(A[i]); i+=1
    if j<len(Dz): out.append(Dz[j]); j+=1
head=lambda x:sum(1 for l in x[:40] if slow(l)); ex=lambda x:sum(rate(l) for l in x[:120] if not slow(l))
print('queue %d lines | descent lines %d | descent among the first 40: before %d, after %d | expected wins in the first 120 lines: before %.1f, after %.1f'%(len(q),len(Dz),head(q),head(out),ex(q),ex(out)))
if '--go' in sys.argv and out!=q and len(out)==len(q):
    open(p+'.tmp','w').write('\n'.join(out)+'\n'); os.replace(p+'.tmp',p); print('queue rewritten')
