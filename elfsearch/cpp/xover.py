"""xover.py SECS SEED HI ids(comma) [LO=.2] [MAXD=4] : crossover of two value sets. Start = record set UNION the best different end set of another run
(live/ends_kaggle.jsonl, slow_ends.jsonl, ends_mac.jsonl; length <= record+MAXD), cooled from a low temperature HI, so the run keeps both solutions' parts and
prunes to a hybrid. A shorter set is scheduled (fit.py), refereed and merged (merge_wins.py) like in slowmac.py. One run per id, one after another."""
import sys,json,time,subprocess,os
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'
T=float(sys.argv[1]); SEED=int(sys.argv[2]); HI=float(sys.argv[3]); Q=['scored_'+x for x in sys.argv[4].split(',')]; X=dict(x.split('=') for x in sys.argv[5:]); LO=float(X.pop('LO',.2)); MAXD=int(X.pop('MAXD',4)); OLD=X.pop('OLD','')   # OLD=file.csv: also use that file's program as a second set
E={}
for f in ('ends_kaggle.jsonl','slow_ends.jsonl','ends_mac.jsonl'):
    if os.path.exists(S+f):
        for l in open(S+f):
            try: d=json.loads(l); E.setdefault(d['id'],[]).append((d['n'],d['vals']))
            except Exception: pass
if OLD:
    for k,g in rd(OLD).items():
        if k in Q: E.setdefault(k,[]).append((len(g),[x for x in dict.fromkeys(replay(P[k],g)) if x not in P[k].start_set]))
for i,k in enumerate(Q):
    B=rd(S+'best.csv'); p=P[k]; b=len(B[k]); rec=[x for x in dict.fromkeys(replay(p,B[k])) if x not in p.start_set]; rs=set(rec); tg=set(p.targets)
    c=sorted(((n,len(set(v)-rs-tg),v) for n,v in E.get(k,[]) if n<=b+MAXD and len(set(v)-rs-tg)>=8),key=lambda x:(x[0],-x[1]))
    if not c: print(time.strftime('%H:%M'),'xover',k,b,'no second set',flush=True); continue
    n2,dif,v2=c[0]; u=rec+[x for x in dict.fromkeys(v2) if x not in rs and x not in p.start_set]; t0=time.time()
    q=launch_x(p,u,[],T,SEED+i,HI,LO,.8,b,10,0,'vslow',{'VSA_NM':'600','VSA_STAGE':'1','VSA_UP':'.6','VSA_PW':'2','VSA_RL':'0','VSA_TR':'1',**X}); o=[l.rstrip('\n') for l in q.stdout]; q.wait()
    z=[l.split() for l in o if l[:2]=='S ']; tr=[l.split() for l in o if l[:3]=='TR ']; m=int(z[-1][2]) if z else 999; w=sorted({l for l in o if l[:2]=='V ' and int(l.split()[2])<b},key=lambda l:int(l.split()[2]))
    if w: m=min(m,int(w[0].split()[2]))
    print(time.strftime('%H:%M'),'xover',k,b,'second %d (%d new values) union %d end %+d'%(n2,dif,len(u),m-b),'hi',HI,'wall %d'%(time.time()-t0),' '.join(x[2]+':'+x[8] for x in tr[::4]),flush=True)
    if w:
        f=S+f'xover_{k}_{SEED+i}.txt'; open(f,'w').write('\n'.join(w)+'\n')
        print(subprocess.run([sys.executable,HERE+'/fit.py',f,'60','1','2'],capture_output=True,text=True).stdout[-300:],subprocess.run([sys.executable,HERE+'/merge_wins.py',HERE+'/fit_wins.jsonl'],capture_output=True,text=True).stdout[-200:],flush=True)
print('done')
