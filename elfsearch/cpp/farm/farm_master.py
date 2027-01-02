"""farm_master.py [PORT] : LAN job server for the Santa annealer (pattern taken from the VQCC engine farm: workers join with one curl line and pull work over HTTP).
Runs on the main Mac next to the project. Workers get: puzzle id, engine arguments and the engine's input line. They post back the engine's result lines.
Every shorter set is turned into a program, refereed and merged HERE (fit.py, merge_wins.py), exactly as for the Mac searches; nothing a worker sends is trusted.
Queue: scratchpad farm/queue.txt, one "ID [CPU_SECONDS]" per line, taken from the top; when it is empty the ids of farm/default.txt are cycled.
Only for a trusted private network; a token from farm/token is needed for every call.
  join a computer:  curl -fsSL "http://THIS-MAC:8766/join.sh?t=mac" | bash     (or t=win; optional: | bash -s -- NAME SLOTS)
  status:           curl "http://127.0.0.1:8766/status?t=TOKEN" """
import sys,os,json,time,threading,subprocess,io,tarfile,random,secrets,glob,re,csv,calendar,math
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs
HERE=os.path.dirname(os.path.abspath(__file__)); CPP=os.path.dirname(HERE); sys.path.insert(0,CPP)
from run_vsa import P,rd,feed_x,replay
S='/Volumes/pics/kaggle/santa/work/'; F=S+'farm/'; LIVE=S+'live/'
PORT=int(sys.argv[1]) if len(sys.argv)>1 else 8766; SECS=int(os.environ.get('SECS',5500)); END=float(os.environ.get('END',0)); AWSEND=float(os.environ.get('AWSEND',1798531020))   # 29 Dec 09:57: the rented machine switches itself off at 10:03 (extended by the user on 28 Dec 18:10)
if not os.path.exists(F+'token'): open(F+'token','w').write(secrets.token_hex(8))
TOKEN=open(F+'token').read().strip(); L=threading.Lock(); FIT=threading.Lock(); W={}; N=[int(time.time())%10**8,0,0,0,0]; JOBS={}   # job numbers start from the clock, so they stay unique across restarts
import hashlib
VER=hashlib.sha256(open(HERE+'/worker.py','rb').read()).hexdigest()[:8]
RESEARCH=os.environ.get('RESEARCH')=='1'      # 29 Dec (user: "can you use the farm to make the research for improving the engines faster ?"): test bench only. Queue lines are handed out, nothing else; no record hunting.
def save():
    """keep machines, running jobs and the rotation position across restarts (call with L held)"""
    try:
        open(F+'state.tmp','w').write(json.dumps({'W':W,'JOBS':{str(k):v for k,v in JOBS.items()},'rot':N[1],'rh':N[2],'sd':N[3],'ex':N[4]})); os.replace(F+'state.tmp',F+'state.json')
    except Exception: pass
try:
    _s=json.load(open(F+'state.json')); W.update(_s['W']); JOBS.update({int(k):v for k,v in _s['JOBS'].items()}); N[1]=_s.get('rot',0); N[2]=_s.get('rh',0); N[3]=_s.get('sd',0); N[4]=_s.get('ex',N[2]//2)
except Exception: pass
ENV={'VSA_NM':'600','VSA_STAGE':'1','VSA_UP':'.6','VSA_PW':'2','VSA_RL':'0','VSA_TR':'1'}
A=json.load(open(LIVE+'starts_all.json')) if os.path.exists(LIVE+'starts_all.json') else {}
def log(*a):
    for i in range(5):      # 1 Jan: a short failure of the external drive made this raise inside the sampler's own error handler and ended the leaderboard updates for two hours
        try:
            with open(F+'farm.log','a') as f: f.write(time.strftime('%H:%M ')+' '.join(map(str,a))+'\n')
            return
        except OSError: time.sleep(2)
ARM_B='5500 hi=2.6 up=.34 a40=11 a60=7'      # 27 Dec: runs are identical above s~2.6 (winners and losers both +16), so start there and cool 1.4x slower through the range that matters
ARM_C='5500 stage'      # 27 Dec: stage 1 cools 5 -> 0.68 in 60% of the time; if its best set is within 3 of the record, 3-4 copies cool 0.68 -> 0.25 on separate slots (go with the winners)
ST2=F+'stage2.jsonl'
def take_stage2():
    try: q=[l for l in open(ST2) if l.strip()]
    except OSError: return None
    if not q: return None
    i=next((n for n,l in enumerate(q) if '"kind": "reheat"' in l),0)      # follow-ups of a fresh record (28 % wins) go before queued tests
    open(ST2+'.tmp','w').write(''.join(q[:i]+q[i+1:])); os.replace(ST2+'.tmp',ST2)
    try: return json.loads(q[i])
    except Exception: return None
WALKF=F+'walk.json'      # chained reheat (28 Dec): the last reheat end set of a puzzle that is at most 1 above the record; half the reheats start from it
try: WALK=json.load(open(WALKF))      # instead of the record, so equal-length relatives of a record are explored too (a walk over the plateau)
except Exception: WALK={}
FU=('arm=hot hi=0.68 lo=0.25 up=.0375',)   # 30 Dec: cold follow-ups won 0 of 21 (hot 1 of 21), so follow-ups are hot only      # 30 Dec: the two follow-up schedules compared on the bench
RH={'0.68':{'hi':0.68,'up':.0375,'secs':2200},'0.5':{'hi':0.5,'up':.011,'secs':1700}}   # reheat: the growth a standard run has at that temperature
def reheat_job(hi=None):
    """next reheat of the rotation: the puzzles our engine improved, most recent win first (wins.jsonl), start temperature alternating 0.68 / 0.5"""
    try: ids=list(dict.fromkeys(json.loads(l)['id'] for l in reversed(open(CPP+'/wins.jsonl').read().splitlines()[35:]) if l.strip()))      # only records set since slow cooling began (26 Dec, line 35 on): on 28 Dec reheats of these won 11 of 88, of the older own records 0 of 65
    except Exception: ids=[]
    if not ids: return None
    N[2]+=1; k=ids[(N[2]//4)%len(ids)]; ex={}
    if 1:      # 28 Dec 15:10 (538 reheats counted): a record we never beat wins 8 % per reheat however often it was tried; one we beat and then failed on 3+ times wins 3 % or less. So the rotation only explores; fresh records get their 5 follow-ups (28 % each) from the queue.
        # 28 Dec 11:35: three of four reheats explore (one hit, 0853, gave 4 steps in 90 minutes; from-scratch runs gave 0 in 50):      # 28 Dec 10:45: every second reheat (was every sixth) explores a record our engine has not improved yet (records of 120-200 steps, explore.txt), to see where else reheat pays
        try: e=[l.split()[0] for l in open(F+'explore.txt') if l.strip()]
        except OSError: e=[]
        if e: N[4]+=1; k='scored_'+e[N[4]%len(e)][-4:]; ex={'kind':'explore'}
        if e and N[4]%3==0 and os.path.exists(F+'explore2.txt'):      # 28 Dec 15:30 (review): every third exploring reheat goes to a record of 200-280 steps (explore2.txt): 120 puzzles, 26,900 steps, never improved by us, 3 runs all day
            e2=[l.split()[0] for l in open(F+'explore2.txt') if l.strip()]
            if e2: k='scored_'+e2[(N[4]//3)%len(e2)][-4:]
    if sum(1 for d in JOBS.values() if d.get('id')==k)>=2 and ex:      # (review) no third copy of a puzzle that two machines are already working on: take the next exploring record instead
        N[4]+=1; k='scored_'+e[N[4]%len(e)][-4:]
    return {'id':k,'vals':None,'from':0,'kind':'reheat','walk':True,'a40':99,'a60':99,**RH[hi or ('0.5' if N[2]%4==1 else '0.68')],**ex}      # walk: start from the last equal-length relative if there is one (2 wins of 2 steps in the first 21 such runs)
LONGOK=False      # set True to hand out 14000 s runs again
def next_id(cur=True,tail=False):
    """(id, seconds) from the queue file, else from the cycled default list, else None"""
    q=[l.split() for l in open(F+'queue.txt')] if os.path.exists(F+'queue.txt') else []; q=[x for x in q if x]
    qi=next((i for i,x in enumerate(q) if cur or not any(t.startswith('eng=') for t in x)),None)      # a worker on an older worker.py cannot build an engine variant: it takes the first line without eng=
    if tail and qi is not None: qi=max([i for i,x in enumerate(q) if (cur or not any(y.startswith('eng=') for y in x)) and not any(y.startswith(('desc=','chain=','wk=')) for y in x)] or [qi])      # 31 Dec: a probe job for a machine that runs far below its usual speed is the LAST plain line; the front is kept for full-strength runs
    if qi is None and RESEARCH: return None
    if qi is not None:
        x=q.pop(qi); open(F+'queue.tmp','w').write('\n'.join(' '.join(y) for y in q)+('\n' if q else '')); os.replace(F+'queue.tmp',F+'queue.txt')
    else:
        d=[l.split() for l in open(F+'default.txt')] if os.path.exists(F+'default.txt') else []; d=[x for x in d if x]
        if not d: return None
        N[1]+=1; c=N[1]%22      # 28 Dec 10:00 mix: of 22 jobs 8 reheats, 12 standard from-scratch runs, 2 long runs: reheat only pays on young records, and from-scratch runs make them
        if LONGOK is False or c not in (0,7,14): return ('reheat',)      # 29 Dec 11:20: no new 4-hour runs today (LONGOK): the farm ends at 19:00 and a worker can only take a new engine build when all its runs have ended      # 29 Dec 09:35: 19 of 22 jobs are exploring reheats (about half the machine time, was a fifth): since 28 Dec 07:20 they gave 0.82 steps per 10 CPU h against 0.55 for long runs and 0.50 for standard ones; job 0 is a long-list run, jobs 7 and 14 soft long / standard      # 28 Dec 18:30 (user: focus on long jobs): per 22 jobs 11 exploring reheats, 7 long runs on recently fallen puzzles, 2 long runs from long.txt, 2 standard = about 80 % of machine time on long runs (was 60 %). Exploring keeps 12 %: it finds the puzzles the long runs then work on (0410 168->164 at 18:12); standard is the weakest arm (0.85 steps per 10 CPU h)      # 15:00: one long run per 22 (they held 15 of the rented machine's 64 slots for 0.95 steps per 10 CPU h)
        if False: pass      # (12:25: 13 reheats, 7 from-scratch, 2 long (from-scratch runs with full work on the rented machine won 4 of ~20: 8 steps)
        elif c in (0,10):
            lg=[l.split()[0] for l in open(F+'long.txt') if l.strip()] if os.path.exists(F+'long.txt') else []
            x=[lg[(N[1]//11)%len(lg)],'14000'] if lg else d[N[1]%len(d)]
        else:
            N[3]+=1; x=d[N[3]%len(d)]
            if N[3]%4:      # 15:00: every second from-scratch run goes to a puzzle that fell in the last 60 wins (a record that just fell is soft: 0054 168->164, 0853 163->159, 0935 153->148); the wide list (records of 110-121 steps) ended level 14 times of 14
                try: sf=list(dict.fromkeys(json.loads(l)['id'] for l in reversed(open(CPP+'/wins.jsonl').read().splitlines()[-100:]) if l.strip()))
                except Exception: sf=[]
                if sf: x=[sf[(N[3]-N[3]//4)%len(sf)][-4:],'14000','soft=1']      # 15:55: long runs on puzzles that fell before are the best arm once their 4-5 hour batches are counted (7 wins, 17 steps in 25 runs today; 5 of 15 last night)
    return 'scored_'+x[0][-4:],(int(x[1]) if len(x)>1 and x[1].isdigit() else SECS),('pool' in x),dict(t.split('=') for t in x[1:] if '=' in t),('stage' in x)   # options: pool, stage, hi=1.5 lo=.25 a40=9 a60=6
def pool_of(k,have):
    """values of other good solutions of puzzle k (the record itself, the file before the last public merge, end sets of our runs up to 6 above the record):
    offered to the engine as ingredients while it cools from scratch (queue line: ID SECS pool)"""
    p=P[k]; b=len(rd(LIVE+'best.csv')[k]); out=dict.fromkeys(x for x in have if x not in p.start_set)
    try:
        g=rd(S+'nb_v94/submission.csv')[k]
        if len(g)<=b+12: out.update(dict.fromkeys(replay(p,g)))
    except Exception: pass
    for f in ('ends_kaggle.jsonl','slow_ends.jsonl','ends_mac.jsonl'):
        try:
            for l in open(LIVE+f):
                if k in l:
                    d=json.loads(l)
                    if d['id']==k and d['n']<=b+6: out.update(dict.fromkeys(d['vals']))
        except Exception: pass
    return [x for x in out if x not in p.start_set and 0<x<=p.limit]
def job(name,slots,wver=''):
    with L:
        W.setdefault(name,{'slots':slots,'jobs':0,'done':0,'wins':0})['last']=time.time(); W[name]['slots']=slots; W[name]['ver']=wver
        if wver!=VER and os.path.exists(F+'force_update'): return {'update':True,'wait':60}      # also a worker too old to report its version: it must update before it gets a job (a job sent along with the update order was dropped)
        if RESEARCH and not (os.path.exists(F+'queue.txt') and open(F+'queue.txt').read().strip()): return {'wait':60}      # test bench: an empty queue means idle
        if name.startswith('aws') and AWSEND and AWSEND-time.time()<900: return {'wait':600}      # 29 Dec: checked before a queue line is taken (41 queued lines were lost to this at 09:50)
        _slow=bool(RESEARCH and time.time()-W[name].get('weakt',0)<5400)
        if _slow and sum(1 for d in JOBS.values() if d.get('name')==name and time.time()-d.get('t0',0)<7200)>=1: return {'wait':300}      # 31 Dec: weak machine = one probe job at a time
        s2=take_stage2() if not (RESEARCH or (END and END-time.time()<1500)) else None
        if not s2:
            x0=next_id(wver==VER,_slow)
            if x0 and x0!=('reheat',) and name.startswith('aws') and AWSEND and AWSEND-time.time()<8000 and 'big' not in x0[3]: x0=('reheat',)      # too little time left on the rented machine for a from-scratch run: reheat instead
            if x0==('reheat',) and RESEARCH: return {'wait':60}
            if x0==('reheat',): s2=reheat_job(); x0=None
        x=(s2['id'],int(s2.get('secs',2200)),False,{'hi':str(s2.get('hi','0.68')),'lo':'0.25','up':str(s2.get('up','.0375')),'a40':str(s2.get('a40',6)),'a60':str(s2.get('a60',4.5)),s2.get('kind','stage2'):'%+d'%s2['from']},False) if s2 else x0      # up: the growth rule follows run time, not temperature; a run that starts at s 0.68 needs the growth a standard run has there (.6*(1-.6/.8)^2)
        if not x: return {'wait':60 if RESEARCH else 120}
        if s2 and s2.get('kind') in ('reheat','explore'):      # 28 Dec 13:15 test: reheats on the rented machine (0.74 of the work in the same seconds) won 10 %, at home 2 % - is the shorter reheat the better one?
            wk=random.choice((0.5,0.74)); x=(x[0],int(x[1]*wk/(0.74 if name.startswith('aws') else 1.0)),x[2],dict(x[3],w=str(wk)),x[4])
        k,secs,usepool,opt,stage=x; hi=float(opt.get('hi',5)); lo=float(opt.get('lo',.25))
        if s2 and s2.get('kind')=='explore': secs=int(secs*max(1.0,len(rd(LIVE+'best.csv')[k])/160))      # a longer record gets proportionally more time (200-280 steps: 1.25x to 1.75x)
        if stage: secs=int(secs*.6); lo=0.68; opt=dict(opt,a40='99',a60='17',stage1='1')
        if END and END-time.time()<1500: return {'wait':600}      # too close to the end of the session for a useful run
        if name.startswith('aws') and not s2: secs=int(secs/.74)      # a c8g core does 0.74 of the work of a Mac core per second (measured 28 Dec): same number of moves for from-scratch runs
        if END: secs=min(secs,int((END-time.time())/1.3))
        if name.startswith('aws') and AWSEND:      # the rented machine switches itself off at AWSEND: nothing may still be running then
            if AWSEND-time.time()<900: return {'wait':600}
            secs=min(secs,int((AWSEND-time.time())/1.08))
        N[0]+=1; seed=30000+(N[0]%100000)*7+random.randrange(5); B=rd(LIVE+'best.csv'); p=P[k]; b=len(B[k])
        v=A[k][0][3] if A.get(k) else [y for y in dict.fromkeys(replay(p,B[k])) if y not in p.start_set]
        if 'rec' in opt: v=[y for y in dict.fromkeys(replay(p,B[k])) if y not in p.start_set]      # 30 Dec: queue option rec=1 = start from the live record as it is now. Without it a plain queue line starts from A, a DIVERSE start set that is longer than the record for 763 of 846 puzzles (found 30 Dec 00:55: the first production test on the bench ran from those)
        if s2: v=[y for y in s2['vals'] if y not in p.start_set and 0<y<=p.limit] if s2.get('vals') else [y for y in dict.fromkeys(replay(p,B[k])) if y not in p.start_set]      # no vals: the record as it is now
        if s2 and s2.get('walk') and k in WALK and WALK[k][0]<=b+1 and set(WALK[k][1])!=set(v): v=[y for y in WALK[k][1] if y not in p.start_set and 0<y<=p.limit]; opt=dict(opt,walk='%+d'%(WALK[k][0]-b))
        n=len(v)+len(p.starts)+60; w=3 if n<=192 else 4 if n<=256 else 5 if n<=320 else 6 if n<=384 else 7
        pool=pool_of(k,set(v)|set(p.starts)) if usepool else []
        lm=None
        if 'lns' in opt:      # 29 Dec: partial re-solve (lns.py; queue option lns=MODE:G): the group's private cone is solved from scratch, every kept value is a free start value; 'best' is the old cone size
            import lns
            md,g=opt['lns'].split(':'); lfeed,lm=lns.make(k,int(g),md,seed,B); n=lm['cone']+lm['keep']+len(p.starts)+60; w=3 if n<=192 else 4 if n<=256 else 5 if n<=320 else 6 if n<=384 else 7; b=lm['cone']
            if lm['cone']<6 or n>440: return {'wait':5}
        sj=None
        if 'st1' in opt or 'st2' in opt:      # 29 Dec: staged solve (staged.py; queue options st1=CUT, then st2=CUT sid=JOB queued by the stage-1 result): the small targets alone, then the large ones with every stage-1 value as a free start
            import staged
            cut=int(opt.get('st1') or opt['st2'])
            if 'st1' in opt:
                lfeed,b,n1,n2=staged.line1(k,cut,B); n=b+len(p.starts)+60; sj={'cut':cut,'s2':int(opt.get('s2',2400))}
                if n1<4 or n2<4: return {'wait':5}
            else:
                V1=next((d['vals'] for d in map(json.loads,open(F+'st1.jsonl')) if str(d.get('sid'))==opt.get('sid')),None) if os.path.exists(F+'st1.jsonl') else None
                if not V1: return {'wait':5}
                lfeed,b,V1,nr=staged.line2(k,cut,V1,B); n=nr+len(V1)+len(p.starts)+60; lm={'cone':b,'keep':len(V1),'keepvals':V1}
                if n>440: return {'wait':5}
            w=staged.width(n)
        fj=None
        if 'feed' in opt:      # test bench: a prepared input line (farm/feeds/NAME.txt, e.g. the union of two value sets); b= sets the engine's 'best'; raw=1 = the result is logged only, never fitted
            if 'b' in opt and int(opt['b'])>b and 'raw' not in opt: log('stale',k,'feed line for length',opt['b'],'dropped: the record is',b); return {'wait':1}      # 31 Dec: a prepared start that is now LONGER than the record never wins (1 of 90 at +1, 0 of 84 at +2/+3)
            lfeed=open(F+'feeds/'+''.join(c for c in opt['feed'] if c.isalnum() or c in '_-')+'.txt').read().strip(); t=lfeed.split(); ns=int(t[2]); nt=int(t[3+ns]); nv=int(t[4+ns+nt]); n=nv+ns+60; b=int(opt.get('b',b)); fj=True
            if n>440: return {'wait':5}
            w=3 if n<=192 else 4 if n<=256 else 5 if n<=320 else 6 if n<=384 else 7
        xenv=dict(x.split(':',1) for x in opt['env'].split('+') if ':' in x) if 'env' in opt else {}      # test bench: extra engine options, env=VSA_LA:1+VSA_LAN:4
        W[name]['jobs']+=1; JOBS[N[0]]={'id':k,'name':name,'t0':time.time(),'best':b,'secs':secs,'seed':seed,'pct':0,'above':None,'beat':time.time(),'pool':len(pool),'tag':('pool ' if pool else '')+('long ' if secs>10000 else '')+' '.join('%s=%s'%i for i in sorted(opt.items())),**({'lns':{'keep':lm['keepvals'],'rec':len(B[k])}} if lm else {}),**({'st1':sj} if sj else {})}; JOBS[N[0]]['tail']=_slow; save()
        return {'ver':VER,'update':os.path.exists(F+'force_update') and wver!=VER,'job':N[0],'id':k,'w':w,'argv':[secs,seed,hi,lo,.8,b,10,.3 if pool else 0],'env':{**(dict(ENV,VSA_UP=opt['up']) if 'up' in opt else ENV),**xenv},**({'eng':''.join(c for c in opt['eng'] if c.isalnum() or c=='_')} if 'eng' in opt else {}),'feed':(lfeed+'\n') if (lm or sj or fj) else feed_x(p,v,pool),'pool':len(pool),'best':b,'a40':float(opt.get('a40',17)),'a60':float(opt.get('a60',8))}
def chain_step(k,b,s,r,n):
    """31 Dec, test bench: CHAINED WALKS (queue option chain=N). Another lineage's equal-length program that shares under 60 % of the values with our record wins 24 % of
    reheats; near relatives (60 %+ shared) win none. A 300 s walk comes back to record length in about 4 of 10 tries and keeps about 88 % of the values, so N walks in a
    row, each from the last equal-length end state, should reach a FAR state of our own. A walk that does not come back is tried again (try= counts all walks, limit 60).
    At 5 links left and at the end the state is saved and standard reheats from it are queued (bench cw, arms far5 / far10). Every link is logged to farm/chain.jsonl."""
    tag=str(r.get('tag','')); tm=re.search(r'\btry=(\d+)',tag); tries=int(tm.group(1)) if tm else 0; p=P[k]; fn='cw_%s_%d'%(k[-4:],b)
    if b!=len(rd(LIVE+'best.csv')[k]): log('chain',k,'ended: the record changed'); return
    lines=[]
    if len(s)>3 and s[2].isdigit() and int(s[2])==b and not r.get('stop') and all(x.isdigit() for x in s[3:]):
        v=[int(x) for x in s[3:] if int(x) not in p.start_set]; ss=list(p.starts); tt=list(p.targets); n-=1
        txt="%s %s %d %s %d %s %d %s\n"%(p.id,p.limit,len(ss),' '.join(map(str,ss)),len(tt),' '.join(map(str,tt)),len(v),' '.join(map(str,v)))
        open(F+'feeds/'+fn+'.txt','w').write(txt); open(F+'chain.jsonl','a').write(json.dumps({'id':k,'b':b,'left':n,'try':tries,'vals':v})+'\n')
        if n in (5,0):
            arm='far5' if n else 'far10'; open(F+'feeds/'+fn+'_'+arm+'.txt','w').write(txt)
            lines+=['%s 2200 a40=99 a60=99 hi=0.68 lo=0.25 up=.0375 bench=cw arm=%s feed=%s_%s b=%d eng=el1'%(k[-4:],arm,fn,arm,b)]*(2 if n else 3)
    if n>0 and tries<60: lines=['%s 300 a40=99 a60=99 hi=0.68 lo=0.25 up=.0375 bench=cw arm=walk chain=%d try=%d eng=el1 %s'%(k[-4:],n,tries+1,('feed=%s b=%d'%(fn,b)) if os.path.exists(F+'feeds/'+fn+'.txt') else 'rec=1')]+lines
    elif n>0: log('chain',k,'gave up after',tries,'walks with',n,'links left')
    if lines:
        with L:
            q=open(F+'queue.txt').read() if os.path.exists(F+'queue.txt') else ''; open(F+'queue.tmp','w').write('\n'.join(lines)+'\n'+q); os.replace(F+'queue.tmp',F+'queue.txt')
def desc_step(k,b,s,v,r,n):
    """31 Dec, test bench: DESCENT of another lineage's LONGER program (queue option desc=N with raw=1 feed=NAME b=ITS LENGTH). The far2 runs gave such starts the
    RECORD length as the engine's 'best', so the engine shrank often only below the record and a step from +3 to +2 was hardly ever caught (4 of 80). Here the run is
    judged against the start's own length. A run that ends shorter writes the new state as feed dz_ID_LEN and queues two runs one level down; a level somebody already
    reached is not started twice. A run without a gain is repeated until N is used up. At record length the state is a far equal-length start of the usual kind: three
    normal runs (bench dz, arm eq) that are fitted and merged like any other. Below the record the normal win path takes over. Every step goes to farm/desc.jsonl."""
    tag=str(r.get('tag','')); p=P[k]; rec=len(rd(LIVE+'best.csv')[k]); kk=k[-4:]; fm=re.search(r'\bfeed=([\w-]+)',tag)
    c=[(int(l.split()[2]),l.split()[3:]) for l in v]
    if len(s)>3 and s[2].isdigit() and int(s[2])<b and not r.get('stop') and all(x.isdigit() for x in s[3:]): c.append((int(s[2]),s[3:]))
    lines=[]; mk=lambda bb,nn,f2: '%s 880 a40=99 a60=99 hi=0.68 lo=0.25 up=.0375 bench=dz arm=d%d desc=%d raw=1 feed=%s b=%d eng=el3 env=VSA_STRETCH:2.5'%(kk,bb-rec,nn,f2,bb)
    if c:
        b2,vals=min(c,key=lambda x:x[0]); vv=[int(x) for x in vals if int(x) not in p.start_set]
        open(F+'desc.jsonl','a').write(json.dumps({'id':k,'from':b,'to':b2,'rec':rec,'seed':r.get('seed'),'vals':vv})+'\n')
        if b2<rec: log('desc',k,'%+d -> %+d: below the record, taken as a win'%(b-rec,b2-rec)); return
        f2='dz_%s_%d'%(kk,b2)
        if os.path.exists(F+'feeds/'+f2+'.txt'): log('desc',k,'%+d -> %+d: level already reached, this branch ends'%(b-rec,b2-rec)); return
        ss=list(p.starts); tt=list(p.targets)
        open(F+'feeds/'+f2+'.txt','w').write("%s %s %d %s %d %s %d %s\n"%(p.id,p.limit,len(ss),' '.join(map(str,ss)),len(tt),' '.join(map(str,tt)),len(vv),' '.join(map(str,vv))))
        if b2>rec: lines=[mk(b2,3,f2)]*2
        else: lines=['%s 880 a40=99 a60=99 hi=0.68 lo=0.25 up=.0375 bench=dz arm=eq feed=%s b=%d eng=el3 env=VSA_STRETCH:2.5'%(kk,f2,rec)]*7
        log('desc',k,'%+d -> %+d'%(b-rec,b2-rec),'next:',len(lines),'runs')
    elif b<=rec: log('desc',k,'ended: the record is now',rec,'and this start has length',b)
    elif n>1 and fm: lines=[mk(b,n-1,fm.group(1))]
    else: log('desc',k,'gave up at %+d'%(b-rec))
    if lines:
        with L:
            q=open(F+'queue.txt').read() if os.path.exists(F+'queue.txt') else ''; open(F+'queue.tmp','w').write('\n'.join(lines)+'\n'+q); os.replace(F+'queue.tmp',F+'queue.txt')
def result(r,name):
    k=r['id']; b=int(r['best']); v=[l for l in r.get('v',[]) if l[:2]=='V ' and l.split()[1]==k and all(t.lstrip('-').isdigit() for t in l.split()[2:])][:40]
    s=r.get('s','').split(); m=min([int(l.split()[2]) for l in v]+([int(s[2])] if len(s)>3 and s[2].isdigit() else [])+[999])
    with L:
        if name in W: W[name]['done']+=1; W[name]['last']=time.time()
        jb=JOBS.pop(r.get('job'),None)
        if jb and (jb.get('tag') or jb.get('pool')): r['tag']=jb.get('tag') or 'pool'
        if jb is None:      # a job from before a restart: clear the oldest entry of that machine and puzzle
            o=sorted((d['t0'],j) for j,d in JOBS.items() if d['name']==name and d['id']==k)
            if o: JOBS.pop(o[0][1])
        save()
    weak=False; _sec=float((jb or {}).get('secs') or 0); _t=str(r.get('tag',''))
    try:
        _e=next((str(l) for l in r.get('x',[]) if str(l)[:2]=='E ' and ' ev ' in str(l)),None)
        if RESEARCH and _e and _sec>=600 and 'bench=' in _t and not r.get('stop') and name in W and 'eng=gr1' not in _t:      # 1 Jan: the growth engine reports the steps of its LAST stage only (about a third of the run), so every full run looked weak and was repeated
            with L:
                _rt=int(re.search(r' ev (\d+)',_e).group(1))/_sec; _h=W[name].setdefault('evr',[]); _ref=sorted(_h)[int(len(_h)*.75)] if len(_h)>=12 else 0
                weak=_ref>0 and _rt<.25*_ref
                if weak: W[name]['weakt']=time.time()
                else: _h.append(round(_rt)); del _h[:-200]; W[name].pop('weakt',None)
    except Exception as e: log('weak',k,'check failed',str(e)[:80])
    log('run',k,b,(r.get('stop') or 'end %+d'%(m-b))+(' WEAK' if weak else '')+(' ['+r['tag']+']' if r.get('tag') else ''),'seed',r.get('seed'),'wall',r.get('wall'),str(r.get('tr',''))[:90],'@'+name)
    if weak and m>=b:      # 31 Dec: a nearly empty run tells nothing: the line goes back (front; a probe line to the end), no chain or descent step, no end state kept
        _n=int((re.search(r'\bwk=(\d+)',_t) or [0,0])[1]); _tl=bool((jb or {}).get('tail')); _ln='%s %d %s'%(k[-4:],int(_sec),re.sub(r'\s*\bwk=\d+','',_t).strip())
        if _tl or _n<2:
            with L:
                q=open(F+'queue.txt').read() if os.path.exists(F+'queue.txt') else ''; open(F+'queue.tmp','w').write((q+('' if q.endswith('\n') or not q else '\n')+_ln+'\n') if _tl else (_ln+' wk=%d\n'%(_n+1)+q)); os.replace(F+'queue.tmp',F+'queue.txt')
        log('weak',k,'run at under a quarter of the usual speed of','@'+name,'| line put back at the',('end' if _tl else 'front') if (_tl or _n<2) else 'nowhere (third time)')
        if r.get('x'): log('x',k,'job',r.get('job'),('['+_t+']') if _t else '',' | '.join(str(l)[:170] for l in r['x'][:3]),'@'+name)
        return
    if RESEARCH and len(s)>3 and s[2].isdigit() and int(s[2])==b and not r.get('stop') and all(x.isdigit() for x in s[3:]): open(F+'ends0.jsonl','a').write(json.dumps({'id':k,'b':b,'tag':r.get('tag'),'seed':r.get('seed'),'vals':list(map(int,s[3:]))})+'\n')      # 31 Dec, test bench: the run's first equal-length state of its cooled half is kept, to test own end states as fresh starting points (scratchpad mkown0.py)
    _cm=re.search(r'\bchain=(\d+)',str(r.get('tag',''))) if RESEARCH else None
    if _cm:
        try: chain_step(k,b,s,r,int(_cm.group(1)))
        except Exception as e: log('chain',k,'error',str(e)[:120])
    _dm=re.search(r'\bdesc=(\d+)',str(r.get('tag',''))) if RESEARCH else None
    if _dm:
        try: desc_step(k,b,s,v,r,int(_dm.group(1)))
        except Exception as e: log('desc',k,'error',str(e)[:120])
    if r.get('x'): log('x',k,'job',r.get('job'),('['+str(r.get('tag'))+']') if r.get('tag') else '',' | '.join(str(l)[:170] for l in r['x'][:3]),'@'+name)
    if 'raw=1' in str(r.get('tag','')):
        if not _dm: return
        _rec=len(rd(LIVE+'best.csv')[k]); v=[l for l in v if int(l.split()[2])<_rec]      # a descent run that went below the record is a real win: fit and merge it
        if not v: return
    sj=(jb or {}).get('st1')
    if sj:      # stage 1 of a staged solve: keep its end set, queue stage 2 at the front
        if len(s)>3 and all(t.isdigit() for t in s[2:]) and not r.get('stop'):
            with L:
                open(F+'st1.jsonl','a').write(json.dumps({'id':k,'cut':sj['cut'],'sid':r.get('job'),'n':int(s[2]),'rec1':b,'vals':list(map(int,s[3:]))})+'\n')
                q=open(F+'queue.txt').read() if os.path.exists(F+'queue.txt') else ''
                open(F+'queue.tmp','w').write('%s %d big=1 st2=%d sid=%s a40=99 a60=99\n'%(k[-4:],sj['s2'],sj['cut'],r.get('job'))+q); os.replace(F+'queue.tmp',F+'queue.txt')
        return
    lj=(jb or {}).get('lns')
    if lj and len(s)>3 and all(t.isdigit() for t in s[2:]): open(F+'lns_ends.jsonl','a').write(json.dumps({'id':k,'tag':r.get('tag'),'b':b,'keep':lj['keep'],'n':int(s[2]),'vals':list(map(int,s[3:]))})+'\n')      # the run's own end set of the dropped part, for study
    if lj: kp=[str(x) for x in lj['keep']]; v=['V %s %d %s'%(k,len(kp)+len(l.split())-3,' '.join(kp+l.split()[3:])) for l in v]      # partial re-solve: whole program = kept values + new cone
    elif 'lns=' in str(r.get('tag','')) or b<len(rd(LIVE+'best.csv')[k])-25: return      # a sub-problem whose job record is gone: its sets cannot be used
    if v:
        f=LIVE+f'farm_{k}_{r.get("seed")}.txt'; open(f,'w').write('\n'.join(v)+'\n')
        with FIT:
            a=subprocess.run([sys.executable,CPP+'/fit.py',f,'60','1','2'],capture_output=True,text=True,cwd=CPP).stdout; c=subprocess.run([sys.executable,CPP+'/merge_wins.py',CPP+'/fit_wins.jsonl'],capture_output=True,text=True,cwd=CPP).stdout
        log('fit',k,('WIN ' if 'kaggle win' in c else '')+' | '.join(x.strip() for x in (a+c).split('\n') if 'kaggle win' in x or 'program' in x or 'record' in x)[:200],'@'+name)
        with L:
            if name in W and 'kaggle win' in c: W[name]['wins']+=1
            if 'kaggle win' in c:      # a new record pays again when reheated at once (0117, 0257, 0854, 0530 on 28 Dec)
                open(ST2,'a').write(''.join(json.dumps({'id':k,'vals':None,'from':0,'kind':'reheat','a40':99,'a60':99,**RH[h]})+'\n' for h in ('0.68','0.5','0.68','0.68','0.68')))
                if RESEARCH and 'bench=' in str(r.get('tag','')):      # 30 Dec, test bench: a fresh record is where reheats win most (28 % each), so it is the place to compare schedules: six follow-ups go to the front of the queue, three hot (0.68 -> 0.25) and three cold (0.32 -> 0.25, no growth), batch f1
                    fu=''.join('%s 880 a40=99 a60=99 rec=1 bench=f1 eng=el3 env=VSA_STRETCH:2.5 %s\n'%(k[-4:],a) for a in FU*10); q=open(F+'queue.txt').read() if os.path.exists(F+'queue.txt') else ''
                    open(F+'queue.tmp','w').write(fu+q); os.replace(F+'queue.tmp',F+'queue.txt'); log('follow',k,'10 short follow-ups queued (bench f1)')
    if lj: return      # a sub-set is not an end set of the puzzle
    if 'stage1' in str(r.get('tag','')) and not r.get('stop') and len(s)>3 and all(t.isdigit() for t in s[2:]) and m-b<=3:
        n=4 if m-b<=1 else 3; open(ST2,'a').write(''.join(json.dumps({'id':k,'vals':list(map(int,s[3:])),'from':m-b})+'\n' for i in range(n))); log('branch',k,b,'stage 1 best %+d ->'%(m-b),n,'copies queued','@'+name)
    if 'reheat' in str(r.get('tag','')) and len(s)>3 and all(t.isdigit() for t in s[2:]):
        with L:
            if v: WALK.pop(k,None)      # a new record: walk on from the record itself
            elif m<=b+1: WALK[k]=[m,list(map(int,s[3:]))]
            open(WALKF+'.tmp','w').write(json.dumps(WALK)); os.replace(WALKF+'.tmp',WALKF)
    if v or 'stage1' in str(r.get('tag','')): pass      # a stage-1 set is a half-cooled state, not an end set
    elif len(s)>3 and all(t.isdigit() for t in s[2:]):
        open(LIVE+'slow_ends.jsonl','a').write(json.dumps({'id':k,'n':m,'vals':list(map(int,s[3:]))})+'\n')
def beat(r,name):
    with L:
        w=W.setdefault(name,{'slots':int(r.get('slots',1)),'jobs':0,'done':0,'wins':0}); w['last']=time.time()
        for x in ('load','ncpu','ver'):
            if x in r: w[x]=r[x]
        for j in r.get('jobs',[]):
            d=JOBS.setdefault(j['job'],{'id':j['id'],'name':name,'t0':time.time()-j.get('wall',0),'best':j.get('best'),'secs':j.get('secs',SECS),'seed':j.get('seed'),'pct':0,'above':None})
            d.update(pct=j.get('pct',0),above=j.get('above'),beat=time.time(),name=name)
        lost=[(k,d) for k,d in JOBS.items() if RESEARCH and 'jobs' in r and d['name']==name and time.time()-max(d.get('beat',0),d['t0'])>900 and 'bench=' in str(d.get('tag',''))]      # 1 Jan: handed out while the server was stalled by the drive, so the answer never arrived: the line goes back to the front
        if lost:
            q=open(F+'queue.txt').read() if os.path.exists(F+'queue.txt') else ''
            open(F+'queue.tmp','w').write(''.join('%s %d %s\n'%(d['id'][-4:],d['secs'],d['tag']) for _,d in lost)+q); os.replace(F+'queue.tmp',F+'queue.txt')
            for k,_ in lost: JOBS.pop(k)
            save(); log('lost',len(lost),'jobs never reported by','@'+name,'| lines put back at the front:',' '.join(d['id'][-4:] for _,d in lost))
    try: n=json.load(open(F+'slots.json')).get(name)      # 1 Jan: slots wanted per machine, {name: number}; the worker follows it without a restart
    except Exception: n=None
    return {'ver':VER,**({'slots':n} if isinstance(n,int) and n>0 else {})}
def esc(x): return str(x).replace('&','&amp;').replace('<','&lt;')
def ago(t):
    t=int(time.time()-t); return '%d s'%t if t<120 else '%d min'%(t//60) if t<7200 else '%.1f h'%(t/3600)
def page():
    now=time.time()
    with L:
        for k in [k for k,d in JOBS.items() if now-d.get('beat',d['t0'])>max(1800,d['secs']*.5) and now-d['t0']>d['secs']*2.2]: JOBS.pop(k)   # a job whose machine went silent
        w={n:dict(x) for n,x in W.items()}; jobs=sorted(JOBS.items(),key=lambda x:(x[1]['name'],x[0]))
    runs=[]; fits=[]; done={}; wins={}
    try:
        for l in open(F+'farm.log'):
            a=l.split()
            if len(a)>3 and a[1] in ('run','fit') and a[-1][:1]=='@':
                n=a[-1][1:]
                if a[1]=='run': runs.append(l.rstrip()); done[n]=done.get(n,0)+1
                elif 'WIN' in a: fits.append(l.rstrip()); wins[n]=wins.get(n,0)+1
    except OSError: pass
    def rd1(f):
        try: return open(LIVE+f).read().strip()
        except OSError: return '?'
    q=[l.split()[0] for l in open(F+'queue.txt') if l.strip()] if os.path.exists(F+'queue.txt') else []
    try: la=os.getloadavg()[0]
    except OSError: la=0
    busy=sum(1 for _,d in jobs)
    h=['<!doctype html><html><head><meta charset="utf-8"><meta http-equiv="refresh" content="20"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Santa farm</title><style>',
       ':root{color-scheme:light dark}body{font:14px/1.45 -apple-system,Segoe UI,sans-serif;margin:24px auto;max-width:1060px;padding:0 16px;background:Canvas;color:CanvasText}h1{font-size:20px;margin:0 0 2px}h2{font-size:15px;margin:26px 0 6px}',
       '.sub{opacity:.65;margin-bottom:14px}.tiles{display:flex;gap:10px;flex-wrap:wrap}.tile{border:1px solid color-mix(in srgb,CanvasText 18%,transparent);border-radius:8px;padding:8px 14px;min-width:120px}.tile b{display:block;font-size:20px}.tile span{opacity:.65;font-size:12px}',
       'table{border-collapse:collapse;width:100%}th,td{text-align:left;padding:4px 10px 4px 0;border-bottom:1px solid color-mix(in srgb,CanvasText 12%,transparent);white-space:nowrap}th{font-weight:600;opacity:.65;font-size:12px}td.n,th.n{text-align:right}',
       '.bar{display:inline-block;width:110px;height:8px;border-radius:4px;background:color-mix(in srgb,CanvasText 14%,transparent);vertical-align:middle;margin-right:6px}.bar i{display:block;height:8px;border-radius:4px;background:#3b82f6}.bar i.hot{background:#d97706}',
       '.ok{color:#16a34a;font-weight:600}.warn{color:#d97706}.mono{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:12px}.dim{opacity:.6}</style></head><body>']
    h.append('<h1>Santa farm</h1><div class="sub">%s &middot; refreshes every 20 s</div><div class="tiles">'%time.strftime('%H:%M:%S'))
    for v,t in ((rd1('last_total'),'submitted score'),(rd1('sub_count_d26'),'submissions used'),(len(w),'machines'),(busy,'searches running'),(sum(done.values()),'runs finished'),(sum(wins.values()),'records beaten'),('%.1f'%la,'main Mac load (%d cores)'%(os.cpu_count() or 0)),(len(q),'queued by hand')):
        h.append('<div class="tile"><b>%s</b><span>%s</span></div>'%(esc(v),t))
    h.append('</div><h2>Machines</h2><table><tr><th>Name</th><th class="n">Slots</th><th class="n">Running</th><th>Load in Docker</th><th class="n">Runs finished</th><th class="n">Records beaten</th><th>Last contact</th><th>Worker version</th></tr>')
    for n,x in sorted(w.items()):
        r=sum(1 for _,d in jobs if d['name']==n); ld=x.get('load'); nc=x.get('ncpu') or 0
        lb='<span class="dim">re-run the join line to report load</span>' if ld is None else '<span class="bar"><i class="%s" style="width:%d%%"></i></span>%.1f of %d CPUs'%('hot' if nc and ld>nc*1.15 else '',min(100,100*ld/max(nc,1)),ld,nc)
        st=now-x['last']; lc='<span class="%s">%s ago</span>'%('warn' if st>900 else '',ago(x['last']))
        v=x.get('ver') or 'first'; vv=esc(v)+('' if v==VER else ' <span class="dim">(current: %s)</span>'%VER)
        h.append('<tr><td>%s</td><td class="n">%s</td><td class="n">%d</td><td>%s</td><td class="n">%d</td><td class="n">%d</td><td>%s</td><td class="mono">%s</td></tr>'%(esc(n),x['slots'],r,lb,done.get(n,0),wins.get(n,0),lc,vv))
    if not w: h.append('<tr><td colspan="8" class="dim">No machine has asked for work since the job server started.</td></tr>')
    h.append('</table><h2>Searches running</h2><table><tr><th>Puzzle</th><th class="n">Record</th><th>Machine</th><th>Progress</th><th class="n">Above record now</th><th>Started</th><th class="n">CPU budget</th></tr>')
    for _,d in jobs:
        el=now-d['t0']; pct=d['pct'] or 0; known=d.get('above') is not None
        pr='<span class="bar"><i style="width:%d%%"></i></span>%d%%'%(pct,pct) if known or pct else '<span class="dim">running %s</span>'%ago(d['t0'])
        ab='%+.1f'%d['above'] if known else ''
        h.append('<tr><td>%s</td><td class="n">%s</td><td>%s</td><td>%s</td><td class="n">%s</td><td>%s ago</td><td class="n">%d min</td></tr>'%(d['id'][-4:],d.get('best') or '',esc(d['name']),pr,ab,ago(d['t0']),d['secs']//60))
    if not jobs: h.append('<tr><td colspan="7" class="dim">Nothing running.</td></tr>')
    h.append('</table><h2>Records beaten by the farm</h2><table>')
    for l in fits[-12:][::-1]: h.append('<tr><td class="mono ok">%s</td></tr>'%esc(l[:190]))
    if not fits: h.append('<tr><td class="dim">None yet. A run takes 40 to 100 minutes; most stop early when they are far above the record.</td></tr>')
    h.append('</table><h2>Latest finished runs</h2><table>')
    for l in runs[-25:][::-1]:
        a=l.split(); h.append('<tr><td class="mono">%s</td></tr>'%esc(' '.join(a[:1]+a[2:])[:170]))
    if not runs: h.append('<tr><td class="dim">None yet.</td></tr>')
    h.append('</table><p class="dim">Work list: %s by hand, then %d puzzles in rotation. Every result is re-checked on the main Mac before it counts.</p></body></html>'%(('%d queued'%len(q)) if q else 'nothing queued',len([1 for l in open(F+'default.txt') if l.strip()]) if os.path.exists(F+'default.txt') else 0))
    return '\n'.join(h)
TESTS=('localtest','dockertest'); LBC={}; HIST=[]; HL=threading.Lock()
def lb_points():
    """one point per downloaded leaderboard file of the last 24 h: time, teams, cutoff rank and score of the top 5 / 3 / 2 %"""
    for f in glob.glob(S+'lb_*/*.csv'):
        m=re.search(r'(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)',f)
        if not m or f in LBC: continue
        try:
            sc=[float(x['Score']) for x in csv.DictReader(open(f))]; n=len(sc)
            LBC[f]={'t':calendar.timegm(time.strptime(m[1],'%Y-%m-%dT%H:%M:%S')),'teams':n,'cut_rank':int(n*.05),'cut':int(sc[int(n*.05)-1]),'bronze_rank':int(n*.10),'bronze':int(sc[int(n*.10)-1]),'gold_rank':10+int(n*.002),'gold':int(sc[10+int(n*.002)-1]),'top3':int(sc[int(n*.03)-1]),'top2':int(sc[int(n*.02)-1]),'sc':sc}
        except Exception: LBC[f]=None
    p={x['t']:x for x in LBC.values() if x and x['t']>time.time()-86400}
    return [p[t] for t in sorted(p)]
def score_points():
    """submitted score over the last day, from the submit loops' logs (HH:MM publish: submitted N ...)"""
    T=S.replace('/s/612400244982/scratchpad/','/-Volumes-pics-kaggle-santa/ace1fa66-8dd6-433f-b3e8-7b9a49f1283f/tasks/'); now=time.time(); lt=time.localtime(now); mid=now-lt.tm_hour*3600-lt.tm_min*60-lt.tm_sec; pts=[]
    for f in (T+'b68d88gf7.output',T+'bhvxmo12m.output',S+'night/autopilot.log'):
        try:
            for m in re.finditer(r'^(\d\d):(\d\d) publish: submitted (\d+)',open(f).read(),re.M):
                t=mid+int(m[1])*3600+int(m[2])*60; t-=86400 if t>now+60 else 0; pts.append((t,int(m[3])))
        except OSError: pass
    out=[]
    for t,v in sorted(set(pts)):
        if t>now-86400 and (not out or v<out[-1][1]): out.append((int(t),v))
    return out
def kaggle_jobs():
    out=[]
    for q in '12345678':      # 30 Dec: notebooks 5-8 exist too (the account runs five batch sessions at most)
        f=LIVE+'logs/s%s.txt'%q
        try:
            if time.time()-os.path.getmtime(f)>2400: continue
            txt=open(f).read()
        except OSError: continue
        done=set(re.findall(r'^(?:run|WIN) (scored_\d+)',txt,re.M)); d={}
        for m in re.finditer(r'^trace (scored_\d+) (\d+) s ([\d.]+) above record ([+-][\d.]+)',txt,re.M): d[m[1]]=(int(m[2]),float(m[3]),float(m[4]))
        for k,(b,sv,ab) in d.items():
            if k not in done: out.append({'id':k[-4:],'best':b,'name':'Kaggle '+q,'group':'kaggle','pct':max(0,min(100,round(100*math.log(5/max(sv,.25))/math.log(20)))),'above':ab})
    return out
def mac_local():
    try: return len(subprocess.run(['pgrep','-f','elfsearch/cpp/vslow[0-9]* '],capture_output=True,text=True,timeout=5).stdout.split())
    except Exception: return 0
def rd1(f):
    try: return int(open(LIVE+f).read().strip())
    except Exception: return None
def api():
    now=time.time()
    with L:
        for k in [k for k,d in JOBS.items() if now-d.get('beat',d['t0'])>max(1800,d['secs']*.5) and now-d['t0']>d['secs']*2.2]: JOBS.pop(k)
        w={n:dict(x) for n,x in W.items() if n not in TESTS}; jobs=[dict(d) for d in JOBS.values() if d['name'] not in TESTS]
    runs=[]; winl=[]; done={}; wins={}; oc={'record':0,'near':0,'far':0,'stop40':0,'stop60':0}
    try:
        for l in open(F+'farm.log'):
            a=l.split()
            if len(a)<5 or a[1] not in ('run','fit') or a[-1][:1]!='@' or a[-1][1:] in TESTS: continue
            n=a[-1][1:]
            if a[1]=='run':
                done[n]=done.get(n,0)+1
                if a[4]=='end' and 'stage1' in l: res='stage 1, best %+d'%int(a[5])
                elif a[4]=='end': e=int(a[5]); res='end %+d'%e; oc['record' if e<0 else 'near' if e<=3 else 'far']+=1
                else: res=' '.join(a[4:8]).rstrip(','); oc['stop40' if '40%' in res else 'stop60']+=1
                runs.append({'t':a[0],'id':a[2][-4:],'best':int(a[3]),'res':res,'name':n})
            elif 'WIN' in a:
                wins[n]=wins.get(n,0)+1; m=re.search(r'kaggle win (scored_\d+) (\d+) -> (\d+)',l); winl.append({'t':a[0],'id':m[1][-4:] if m else a[2][-4:],'old':int(m[2]) if m else None,'new':int(m[3]) if m else None,'name':n})
    except OSError: pass
    sub=rd1('last_total'); lb=lb_points(); cur=None
    if lb:
        x=lb[-1]; cur={k:x[k] for k in ('t','teams','cut_rank','cut','bronze_rank','bronze','gold_rank','gold','top3','top2')}
        if sub: cur['rank']=sum(1 for v in x['sc'] if v<sub)+1
    ms=[]
    try: la=round(os.getloadavg()[0],1)
    except OSError: la=None
    ms.append({'name':'This Mac','kind':'main','slots':3,'running':mac_local(),'load':la,'ncpu':os.cpu_count(),'last':now,'done':done.get('this-mac'),'wins':wins.get('this-mac'),'ok':True})
    for d in jobs+runs+winl:
        if d.get('name')=='this-mac': d['name']='This Mac'      # this Mac's own three slots pull from the same queue: one row, not two
    for n,x in sorted(w.items()):
        if n=='this-mac': continue
        ms.append({'name':n,'kind':'farm','slots':x['slots'],'running':sum(1 for d in jobs if d['name']==n),'load':x.get('load'),'ncpu':x.get('ncpu'),'last':x['last'],'done':done.get(n,0),'wins':wins.get(n,0),'ok':now-x['last']<900 or x.get('load') is None,'old':(x.get('ver') or '')!=VER})
    kj=kaggle_jobs()
    fj=[{'id':d['id'][-4:],'best':d.get('best'),'name':d['name'],'group':'farm','pct':d.get('pct') or 0,'above':d.get('above'),'t0':d['t0'],'secs':d['secs']} for d in jobs]
    with HL: hist=[h for h in HIST if h['t']>now-43200]
    sp=score_points()
    return {'ts':now,'sub':sub,'subs':rd1('sub_count_d26'),'cap':160 if now>=1798416000 else 80,'lb':cur,'lb_hist':[[x['t'],x['cut']] for x in lb],'lb_bronze':[[x['t'],x['bronze']] for x in lb],'score_hist':sp,'machines':ms,'jobs':fj+kj,'kaggle_n':len(kj),
            'outcomes':oc,'wins':winl[-12:][::-1],'runs':runs[-14:][::-1],'hist':hist,'rotation':len([1 for l in open(F+'default.txt') if l.strip()]) if os.path.exists(F+'default.txt') else 0}
def sampler():
    """once a minute: keep a load history for the page; every 20 minutes: a fresh leaderboard"""
    try:
        for l in open(F+'history.jsonl'):
            h=json.loads(l)
            if h['t']>time.time()-43200: HIST.append(h)
    except Exception: pass
    lastlb=0
    while True:
        try:
            now=time.time()
            with L: w={n:dict(x) for n,x in W.items() if n not in TESTS}; run={}
            with L:
                for d in JOBS.values(): run[d['name']]=run.get(d['name'],0)+1
            m={'This Mac':[mac_local(),round(os.getloadavg()[0],1),os.cpu_count()]}
            for n,x in w.items():
                if n!='this-mac' and now-x['last']<900: m[n]=[run.get(n,0),x.get('load'),x.get('ncpu')]
            h={'t':int(now),'m':m}
            with HL: HIST.append(h); del HIST[:-800]
            open(F+'history.jsonl','a').write(json.dumps(h)+'\n')
            if now-lastlb>1200:
                lastlb=now; subprocess.run(['bash',S+'lb.sh',time.strftime('d%H%M')],capture_output=True,timeout=180)
        except Exception as e: log('sampler',type(e).__name__,str(e)[:100])
        time.sleep(60)
JOIN='''#!/bin/bash
# Santa farm worker installer (needs Docker, started):  curl -fsSL "__M__/join.sh?t=mac" | bash      (or t=win)
# Optional: | bash -s -- NAME SLOTS   to choose the name and how many searches run at once (default: Docker's CPU count minus 2)
set -e
MASTER=__M__; TOKEN=__T__
docker info >/dev/null 2>&1 || { echo "Docker is not installed or not running: start Docker Desktop first"; exit 1; }
H=$(hostname 2>/dev/null | cut -d. -f1 | tr -cd 'A-Za-z0-9-' | cut -c1-20); NAME=${1:-__K__-${H:-pc}}
C=$(docker info --format '{{.NCPU}}' 2>/dev/null || echo 4); A=$(( C - 2 )); [ "$A" -lt 1 ] && A=1; SLOTS=${2:-$A}
echo "Joining as $NAME with $SLOTS search slots (Docker has $C CPUs)"
curl -fsSL "$MASTER/bundle.tgz?t=$TOKEN" | docker build -t santa-worker -
docker rm -f santa-worker >/dev/null 2>&1 || true
docker run -d --name santa-worker --restart unless-stopped -e MASTER=$MASTER -e NAME=$NAME -e SLOTS=$SLOTS -e TOKEN=$TOKEN santa-worker
echo "Started $NAME with $SLOTS search slots.  Watch: docker logs -f santa-worker    Stop: docker rm -f santa-worker"
'''
def bundle():
    b=io.BytesIO()
    with tarfile.open(fileobj=b,mode='w:gz') as t:
        for n,p in (('Dockerfile',HERE+'/Dockerfile'),('worker.py',HERE+'/worker.py'),('vslow.cpp',CPP+'/vslow.cpp')): t.add(p,arcname=n)
    return b.getvalue()
class H(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def out(self,code,body,ct='text/plain; charset=utf-8'):
        body=body if isinstance(body,bytes) else body.encode(); self.send_response(code); self.send_header('Content-Type',ct); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        u=urlsplit(self.path); t=parse_qs(u.query).get('t',[''])[0]
        host='http://'+self.headers.get('Host','127.0.0.1:%d'%PORT)
        if u.path in ('/','/index.html'): return self.out(200,open(HERE+'/dash.html','rb').read(),'text/html; charset=utf-8')      # read-only dashboard, no token (private network)
        if u.path=='/api': return self.out(200,json.dumps(api()),'application/json')
        if u.path=='/plain': return self.out(200,page(),'text/html; charset=utf-8')      # read-only status page, no token (private network)
        if u.path=='/join.sh' and t in ('mac','win'):      # easy launch asked for by the user: a short word instead of the token (private network only)
            return self.out(200,JOIN.replace('__M__',host).replace('__T__',TOKEN).replace('__K__',t),'text/x-shellscript')
        if not secrets.compare_digest(t,TOKEN): return self.out(403,'token needed\n')
        if u.path=='/join.sh': return self.out(200,JOIN.replace('__M__',host).replace('__T__',TOKEN).replace('__K__','pc'),'text/x-shellscript')
        if u.path=='/bundle.tgz': return self.out(200,bundle(),'application/gzip')
        if u.path=='/worker.py': return self.out(200,open(HERE+'/worker.py').read())
        if u.path.startswith('/eng/') and u.path.endswith('.cpp'):      # test bench: the source of an engine variant, built by the worker for its own processor
            f=F+'eng/'+''.join(c for c in u.path[5:-4] if c.isalnum() or c=='_')+'.cpp'
            return self.out(200,open(f,'rb').read()) if os.path.exists(f) else self.out(404,'no such engine\n')
        if u.path=='/status':
            with L: w=dict(W); j=dict(JOBS)
            q=len([l for l in open(F+'queue.txt') if l.strip()]) if os.path.exists(F+'queue.txt') else 0
            o=[time.strftime('%H:%M')+f' queue {q} running {len(j)}']+[f'{n}: slots {x["slots"]} jobs {x["jobs"]} done {x["done"]} wins {x["wins"]} last contact {int(time.time()-x["last"])} s ago' for n,x in w.items()]
            return self.out(200,'\n'.join(o)+'\n')
        self.out(404,'not found\n')
    def do_POST(self):
        try:
            n=int(self.headers.get('Content-Length','0'))
            if n>4_000_000: return self.out(413,'{}')
            r=json.loads(self.rfile.read(n)); name=str(r.get('name','?'))[:40]
            if not secrets.compare_digest(str(r.get('token','')),TOKEN): return self.out(403,'{}')
            if self.path=='/job': return self.out(200,json.dumps(job(name,int(r.get('slots',1)),str(r.get('ver',''))[:12])),'application/json')
            if self.path=='/beat': return self.out(200,json.dumps(beat(r,name)),'application/json')
            if self.path=='/result':
                threading.Thread(target=result,args=(r,name)).start(); return self.out(200,'{"ok":true}','application/json')
            self.out(404,'{}')
        except Exception as e:
            log('error',type(e).__name__,str(e)[:120]); self.out(400,'{}')
if __name__=='__main__':
    log('master start port',PORT); threading.Thread(target=sampler,daemon=True).start(); ThreadingHTTPServer(('0.0.0.0',PORT),H).serve_forever()
