"""qorder.py [--go] : keep the bench queue record-capable. Lines that start from a record or an equal-length start (every batch except the descent batch dz and pure
tests) go first; descent lines (bench=dz without arm=eq) are dealt in as every 4th line. Order inside each group is kept. Rule (user, 29 and 31 Dec, 1 Jan):
about three slots in four must be able to produce a record."""
import os,sys,re
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; p=S+'farm/queue.txt'; q=[l for l in open(p).read().split('\n') if l.strip()]
slow=lambda l:'bench=dz' in l and 'arm=eq' not in l
rank={'fresh':0,'kbe':0,'eq0':1,'eq1':1,'eqx':1,'len2':2,'own0':2,'gap':2}
def key(l):
    m=re.search(r'bench=(\w+)',l); return rank.get(m.group(1) if m else '',3)
A=[l for l in q if not slow(l)]; Dz=[l for l in q if slow(l)]; A=[l for _,_,l in sorted((key(l),i,l) for i,l in enumerate(A))]
out=[]; i=j=0
while i<len(A) or j<len(Dz):
    for _ in range(3):
        if i<len(A): out.append(A[i]); i+=1
    if j<len(Dz): out.append(Dz[j]); j+=1
head=lambda x:sum(1 for l in x[:40] if slow(l))
print('queue %d lines | descent lines %d | descent among the first 40: before %d, after %d'%(len(q),len(Dz),head(q),head(out)))
if '--go' in sys.argv and out!=q and len(out)==len(q):
    open(p+'.tmp','w').write('\n'.join(out)+'\n'); os.replace(p+'.tmp',p); print('queue rewritten')
