"""mkown0.py a|b [--go] : bench batch own0 = is an OWN equal-length relative of a WORN record a fresh starting point? (31 Dec. Known: another lineage's equal-length
program wins 23 % of reheats where the worn record wins 0-3 %; own relatives were no better than the record on YOUNG records, farm walk mode 28-29 Dec: 3 of 42 against 9.5 %.)
  a : 40 worn records (6+ record-start runs at the current length, classes eq39 / mix30 / mix40, 120-230 steps, the most-tried first) get one 300 s reheat (arm walk);
      the job server keeps each run's first equal-length state of its cooled half in farm/ends0.jsonl.
  b : for every walk that came back to record length with a different value set: two standard reheats from that state (arm own) and one from the record (arm rec)."""
import sys,os,json,re,glob,collections
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P,feed,starts_of
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; B=rd(S+'live/best.csv'); R=json.load(open(S+'resid.json')); GO='--go' in sys.argv
def cls(k):
    p=P[k]; b=[t.bit_length() for t in p.targets]; m=sum(b)/len(b)
    if R[k][1]: return 'eq%d'%(10*round((m+1)/10)-1) if m>30 else 'tiny'
    return 'mix%d'%(10*int(m//10))
def vals(k,prog):
    t=feed(P[k],prog).split(); ns=int(t[2]); nt=int(t[3+ns]); nv=int(t[4+ns+nt]); return set(t[5+ns+nt:5+ns+nt+nv])
def front(lines):
    p=S+'farm/queue.txt'; q=[l for l in open(p).read().split('\n') if l.strip()]; open(p+'.tmp','w').write('\n'.join(lines+q)+'\n'); os.replace(p+'.tmp',p); print('queued',len(lines),'lines in front of',len(q))
if sys.argv[1]=='a':
    same=collections.Counter(); busy=set()
    for l in open(S+'farm/farm.log',errors='replace'):
        m=re.match(r'\d\d:\d\d run (scored_\d+) (\d+) end [+-]\d+ \[([^\]]*)\]',l)
        if m and not any(x in m.group(3) for x in ('lns','st1','st2','feed')) and m.group(1) in B and int(m.group(2))==len(B[m.group(1)]): same[m.group(1)]+=1
    seen=collections.Counter()
    for f in glob.glob(S+'r[0-9]*logs/s*.txt')+glob.glob(S+'live/logs/s[1-8].txt'):
        for m in re.finditer(r'\brunf? (scored_\d+) (\d+) [^\n]*?wall (\d+)',open(f,errors='replace').read()): seen[m.group(0)]=1
    for txt in seen:
        k,b=txt.split()[1:3]
        if k in B and int(b)==len(B[k]): same[k]+=1
    for l in open(S+'farm/queue.txt'):
        if l.strip(): busy.add('scored_'+l.split()[0])
    pool=[k for k in sorted(B) if k not in busy and cls(k) in ('eq39','mix30','mix40') and 120<=len(B[k])<=230 and same[k]>=6]
    pool.sort(key=lambda k:-same[k]); A=pool[:40]
    print('worn records',len(pool),'| chosen 40: tries',sorted(collections.Counter(same[k] for k in A).items()),'| classes',sorted(collections.Counter(cls(k) for k in A).items()),'| lengths',sorted(collections.Counter(len(B[k])//20*20 for k in A).items()))
    if GO:
        json.dump({k:same[k] for k in A},open(S+'own0_ids.json','w'))
        front(['%s 300 a40=99 a60=99 hi=0.68 lo=0.25 up=.0375 bench=own0 arm=walk rec=1 eng=el1'%k[-4:] for k in A])
else:
    ids=json.load(open(S+'own0_ids.json')); E={}
    for l in open(S+'farm/ends0.jsonl'):
        d=json.loads(l); k=d['id']
        if k in ids and 'bench=own0' in str(d.get('tag')) and 'arm=walk' in str(d.get('tag')) and d['b']==len(B[k]):
            ve={str(x) for x in d['vals']}; vr=vals(k,B[k])
            if ve!=vr and len(ve)==len(vr): E[k]=(len(vr&ve)/len(vr),d['vals'])
    print('walks that came back to record length with another value set:',len(E),'of',len(ids),'| share with the record:',' '.join('%.0f%%'%(100*v[0]) for v in sorted(E.values())))
    if GO:
        own=[]; rec=[]
        for k,(sh,v) in sorted(E.items(),key=lambda x:x[1][0]):
            p=P[k]; s=starts_of(p); t=list(p.targets); v=[x for x in v if x not in set(s)]
            nm='own0_%s'%k[-4:]; open(S+'farm/feeds/'+nm+'.txt','w').write(f"{p.id} {p.limit} {len(s)} {' '.join(map(str,s))} {len(t)} {' '.join(map(str,t))} {len(v)} {' '.join(map(str,v))}\n")
            own.append('%s 2200 a40=99 a60=99 hi=0.68 lo=0.25 up=.0375 bench=own0 arm=own feed=%s b=%d eng=el1'%(k[-4:],nm,len(B[k])))
            rec.append('%s 2200 a40=99 a60=99 hi=0.68 lo=0.25 up=.0375 bench=own0 arm=rec rec=1 eng=el1'%k[-4:])
        json.dump({k:v[0] for k,v in E.items()},open(S+'own0_pick.json','w')); front(own+rec+own)
