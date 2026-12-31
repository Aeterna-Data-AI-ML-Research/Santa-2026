"""kickrun.py SECS ARMS ID.. [seeds=N] [par=N] : paired test of the base kick on live records. ARMS = comma list of name:hi:kick:kd:ed  (kick 0 = plain reheat).
Per run: size after the kicks, end size against the start, share of the start's helper values and of its SHARED helper values kept, shorter sets (to bw/kick_wins.txt)."""
import sys,subprocess,os,time,json,collections,statistics
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
sys.path.insert(0,'/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad')
from run_vsa import rd,P,feed
import region
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
X=dict(a.split('=') for a in sys.argv[3:] if '=' in a); secs=int(sys.argv[1]); arms=[a.split(':') for a in sys.argv[2].split(',')]; ids=['scored_'+a[-4:] for a in sys.argv[3:] if '=' not in a]
B=rd(S+'live/best.csv'); jobs=[]
def shared(k,vals):
    p=P[k]; st=set(p.start_set); tg=set(p.targets)-st; PR,order=region.derive(set(vals)-st,st,p.limit); need=region.needs(PR,order,tg,st); return {z for z in order if z not in tg and len(need[z])>=2},{z for z in order if z not in tg}
def one(j):
    k,line,nv,arm,seed,sh,hp=j; name,hi,kick,kd,ed=arm[:5]; kb=arm[5] if len(arm)>5 else '0'; ns=len(P[k].starts); n=nv+ns+60; w=3 if n<=192 else 4 if n<=256 else 5
    env={**os.environ,'VSA_NM':'600','VSA_STAGE':'1','VSA_UP':'.0375','VSA_PW':'2','VSA_RL':'0','VSA_TR':'1'}
    if int(kick): env.update({'VSA_KICK':kick,'VSA_KD':kd,'VSA_ED':ed})
    if int(kick) and kb=='1': env['VSA_KB']='1'
    o=subprocess.run(['nice','-n','10',S+'bw/vkick%d'%w,str(secs),str(seed),hi,'0.25','.8',str(nv),'10','0'],input=line,capture_output=True,text=True,env=env).stdout.splitlines()
    ke=[l for l in o if l[:2]=='KE']; s=[l.split() for l in o if l[:2]=='S ']; v=[l for l in o if l[:2]=='V ' and int(l.split()[2])<nv]
    end=int(s[-1][2]) if s else None; es=set(int(x) for x in s[-1][3:]) if s else set()
    if v: open(S+'bw/kick_wins.txt','a').write('\n'.join(v)+'\n')
    best=min([nv]+[int(l.split()[2]) for l in v])
    if s: open(S+'bw/kick_states.jsonl','a').write(json.dumps({'id':k,'arm':name,'seed':seed,'secs':secs,'b':nv,'end':end,'vals':[int(x) for x in s[-1][3:]]})+'\n')
    return dict(id=k[-4:],arm=name,seed=seed,nv=nv,kicked=int(ke[0].split('->')[1].split(',')[0]) if ke else nv,nk=int(ke[0].split()[3]) if ke else 0,end=end,best=best,keep=len(hp&es)/max(1,len(hp)),keeps=len(sh&es)/max(1,len(sh)))
for k in ids:
    line=feed(P[k],B[k])+'\n'; t=line.split(); nsx=int(t[2]); nt=int(t[3+nsx]); nv=int(t[4+nsx+nt]); vals=[int(x) for x in t[5+nsx+nt:5+nsx+nt+nv]]; sh,hp=shared(k,vals)
    for arm in arms:
        for seed in range(1,int(X.get('seeds',1))+1): jobs.append((k,line,nv,arm,seed,sh,hp))
t0=time.time(); res=[]
with ThreadPoolExecutor(int(X.get('par',2))) as ex:
    for r in ex.map(one,jobs):
        res.append(r); print('%s %-8s seed %d | size %d, after %d kicks %+d | end %s best %+d | helpers kept %.0f%%, shared helpers kept %.0f%%'%(r['id'],r['arm'],r['seed'],r['nv'],r['nk'],r['kicked']-r['nv'],('%+d'%(r['end']-r['nv'])) if r['end'] else '?',r['best']-r['nv'],100*r['keep'],100*r['keeps']),flush=True)
json.dump(res,open(S+'bw/kick_%d.json'%int(t0),'w'))
print('arm       runs  ended shorter  level  +1  +2 or more | mean end | helpers kept | shared helpers kept')
for arm in arms:
    R=[r for r in res if r['arm']==arm[0] and r['end']]
    if R: print('%-8s %4d %8d %8d %5d %6d     | %+.2f | %.0f%% | %.0f%%'%(arm[0],len(R),sum(r['best']<r['nv'] for r in R),sum(r['end']==r['nv'] and r['best']==r['nv'] for r in R),sum(r['end']==r['nv']+1 for r in R),sum(r['end']>=r['nv']+2 for r in R),statistics.mean(r['end']-r['nv'] for r in R),100*statistics.mean(r['keep'] for r in R),100*statistics.mean(r['keeps'] for r in R)))
print('%.0f s'%(time.time()-t0))
