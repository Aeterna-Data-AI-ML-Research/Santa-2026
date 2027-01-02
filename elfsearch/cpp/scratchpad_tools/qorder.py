"""qorder.py [--go] : keep the bench queue record-capable and ranked by measured yield. Every line gets the expected win rate of its run:
record-start lines (rec=1) the rate of their puzzle from prio.json (prio.py: class, earlier wins, tries at the current length); equal-length starts of another
lineage 5 % when they share under 60 % of the values (arms s30 s60 far mid bank n1), else 0.5 %. Highest rate first, order kept inside equal rates; descent lines
(bench=dz without arm=eq) are dealt in as every 4th line. Rule (user, 29 and 31 Dec, 1 Jan): about three slots in four must be able to produce a record."""
import os,sys,re,json
S='/Volumes/pics/kaggle/santa/work/'; p=S+'farm/queue.txt'; q=[l for l in open(p).read().split('\n') if l.strip()]
PR=json.load(open(S+'prio.json')) if os.path.exists(S+'prio.json') else {}
slow=lambda l:('bench=dz' in l and 'arm=eq' not in l) or 'bench=gr1 ' in l      # gr1 (1 Jan): from-nothing runs, research share
r0=lambda k:PR.get(k,.02)
def rate(l):
    k='scored_'+l.split()[0][-4:]; a=re.search(r'arm=(\w+)',l); a=a.group(1) if a else ''
    if 'bench=gap2 ' in l: return .025      # 1 Jan 21:00: 0 wins in the first 35 runs (.06 before): behind the records with a better measured rate
    if 'bench=f2 ' in l or ('bench=eq1' in l and a=='n1') or 'bench=ex1 ' in l or 'bench=gh1 ' in l: return .09      # new programs from another engine: first standard runs won 4 of 45 (Kaggle round 35)
    if 'bench=ind ' in l: return .1      # 2 Jan 15:55: repeated independent runs on close puzzles (hl/mkind.py), the day's main test
    if 'bench=s2 ' in l: return .04      # 2 Jan 11:05: paired full / short on all records, in the order of mks2.py (least tried first)
    if 'bench=mr ' in l: return max(r0(k),.03)+.02      # 1 Jan 23:40: paired old / new engine on real records, ahead of the plain lines
    if 'feed=' in l: return .05 if a in ('s30','s60','far','mid','bank','n1','eq') else .005
    r=PR.get(k,.02)
    return r*(.5 if 'bench=h1' in l else 1)      # hot 1.2 runs were never better than standard
q0=list(q)
def short(l):      # 2 Jan 01:35: standard reheats of a record stop at 40 % of the cooling (two thirds of 62 wins came before that): 880 s, cooled as a 2200 s run
    if 'bench=s2 ' in l: return l
    if ('rec=1' not in l and 'bench=dz' not in l) or 'hi=0.68' not in l or l.split()[1] not in ('2200','1100') or 'VSA_STRETCH' in l: return l.replace('eng=el2 ','eng=el3 ')
    l=' '.join([l.split()[0],'880']+l.split()[2:]); l=re.sub(r'eng=(el1|el2|me2|me3)\b','eng=el3',l)
    if 'eng=el3' not in l: return ' '.join([l.split()[0],'2200']+l.split()[2:])
    return re.sub(r'env=(\S+)',r'env=\1+VSA_STRETCH:2.5',l) if 'env=' in l else l+' env=VSA_STRETCH:2.5'
q=[short(l) for l in q]; MS=[l for l in q if ' bench=ms' in l]; q=[l for l in q if ' bench=ms' not in l]      # 1 Jan 22:20: paired method tests (bench=ms...), dealt in by running time: at most a quarter of the slots' time
A=[l for l in q if not slow(l)]; Dz=sorted([l for l in q if slow(l)],key=lambda l:'bench=gr1 ' not in l); A=[l for _,_,l in sorted((-rate(l),i,l) for i,l in enumerate(A))]
out=[]; i=j=0
while i<len(A) or j<len(Dz):
    for _ in range(3):
        if i<len(A): out.append(A[i]); i+=1
    if j<len(Dz): out.append(Dz[j]); j+=1
head0=out; sec=lambda l:int(l.split()[1]) if len(l.split())>1 and l.split()[1].isdigit() else 2200
def deal(ms,rest):
    o=[]; tm=0.; to=2200.; ms=list(ms)
    for l in rest:
        while ms and tm+sec(ms[0])<=to*.36: tm+=sec(ms[0]); o.append(ms.pop(0))
        o.append(l); to+=sec(l)
    return o+ms
head=lambda x:sum(1 for l in x[:40] if slow(l)); ex=lambda x:sum(rate(l) for l in x[:120] if not slow(l))
print('queue %d lines | descent lines %d | descent among the first 40: before %d, after %d | expected wins in the first 120 lines: before %.1f, after %.1f'%(len(q),len(Dz),head(q),head(out),ex(q),ex(out)))
out=deal(MS,out)
if '--go' in sys.argv and out!=q0 and len(out)==len(q0):
    open(p+'.tmp','w').write('\n'.join(out)+'\n'); os.replace(p+'.tmp',p); print('queue rewritten')
