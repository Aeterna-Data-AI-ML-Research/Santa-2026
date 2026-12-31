"""seedtest.py [POLISH_S] [ANNEAL_S] [NCTRL] : is a win "one new value, then downhill"? For the 13 exact win pairs (essence3.json) every value of the in-set that can
be built directly from the start program is added to the start AND pinned (given to the engine as one more target). Then (p) deep polish, (c) cold anneal 0.35 -> 0.25.
A hit = a valid set at least one value shorter than the start, the pinned value included. Controls: random values built from two values of the start, same treatment."""
import sys,json,os,random,subprocess,time,collections
from concurrent.futures import ThreadPoolExecutor
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
sys.path.insert(0,S)
from region import par
PS=sys.argv[1] if len(sys.argv)>1 else '8'; AS=sys.argv[2] if len(sys.argv)>2 else '20'; NC=int(sys.argv[3]) if len(sys.argv)>3 else 4
E=json.load(open(S+'essence3.json')); random.seed(5); jobs=[]
for pi,e in enumerate(E):
    k,fd=e[0],e[1]; X=e[-1]; I=set(X['I']); t=open(S+'farm/feeds/'+fd+'.txt').read().split(); L=int(t[1]); ns=int(t[2]); st=[int(x) for x in t[3:3+ns]]; nt=int(t[3+ns]); tg=[int(x) for x in t[4+ns:4+ns+nt]]; nv=int(t[4+ns+nt]); A=[int(x) for x in t[5+ns+nt:5+ns+nt+nv]]
    D=set(A)|set(st); seeds=[('in',r) for r in sorted(I) if r not in D and par(r,D,L)]; ctl=[]; Dl=sorted(D)
    while len(ctl)<NC:
        a,b=random.choice(Dl),random.choice(Dl); c=random.choice([a+b,abs(a-b),a*b])
        if 1<c<=L and c not in D and c not in I and c not in ctl: ctl.append(c)
    for kind,r in seeds+[('ctl',c) for c in ctl]:
        line=' '.join(map(str,[k,L,ns]+st+[nt+1]+tg+[r]+[nv+1]+A+[r]))+'\n'
        for mode in 'pc': jobs.append((pi,k,kind,r,mode,line,nv,ns))
print('jobs',len(jobs),'pairs',len(E),flush=True)
PE={'VSA_NM':'1200','VSA_UP':'0','VSA_RL':'0','VSA_MS':'100','VSA_H':'100','VSA_DP':'100','VSA_FR':'1','VSA_DW':'100','VSA_DQ':'100','VSA_POLISH':'2','VSA_K1':'100','VSA_POLISH2':'40','VSA_POLISH3':'1','VSA_POLISH4':'1','VSA_EQ':'1','VSA_PT':PS}
CE={'VSA_NM':'600','VSA_STAGE':'1','VSA_UP':'.0375','VSA_PW':'2','VSA_RL':'0','VSA_TR':'1'}
def one(j):
    pi,k,kind,r,mode,line,nv,ns=j; n=nv+ns+61; w=3 if n<=192 else 4 if n<=256 else 5
    if mode=='p': cmd=[S+'sub/veq%d'%w,'1','1','0.3','0.3','.8',str(nv+1),'10','0']; env={**os.environ,**PE}
    else: cmd=[S+'bw/vkick%d'%w,AS,'1','0.35','0.25','.8',str(nv+1),'10','0']; env={**os.environ,**CE}
    o=subprocess.run(['nice','-n','10']+cmd,input=line,capture_output=True,text=True,env=env).stdout.splitlines()
    best=min([nv+1]+[int(l.split()[2]) for l in o if l[:2]=='V ']); return (pi,k,kind,r,mode,best-nv)
res=collections.defaultdict(list); t0=time.time()
with ThreadPoolExecutor(3) as ex:
    for pi,k,kind,r,mode,d in ex.map(one,jobs):
        res[(pi,k)].append((kind,r,mode,d))
        if d<0: print('HIT pair %d %s %s value %d mode %s: %+d against the start'%(pi,k[-4:],kind,r,mode,d),flush=True)
print('pair puzzle | in-seeds tried, hits polish / cold | controls tried, hits polish / cold | best end of a seed (0 = start length, +1 = seed simply stays)')
T=collections.Counter()
for (pi,k),v in sorted(res.items()):
    f=lambda kind,mode:[d for a,_,m,d in v if a==kind and m==mode]
    ip,ic,cp,cc=f('in','p'),f('in','c'),f('ctl','p'),f('ctl','c')
    print('%2d %s | %2d  %d / %d | %d  %d / %d | in %+d, control %+d'%(pi,k[-4:],len(ip),sum(d<0 for d in ip),sum(d<0 for d in ic),len(cp),sum(d<0 for d in cp),sum(d<0 for d in cc),min(ip+ic+[9]),min(cp+cc+[9])))
    for nm,x in (('in_p',ip),('in_c',ic),('ctl_p',cp),('ctl_c',cc)): T[nm]+=sum(d<0 for d in x); T[nm+'_n']+=len(x); T[nm+'_0']+=sum(d==0 for d in x)
print('totals: in-seeds polish %d/%d (level %d), cold %d/%d (level %d) | controls polish %d/%d (level %d), cold %d/%d (level %d) | %.0f s'%(T['in_p'],T['in_p_n'],T['in_p_0'],T['in_c'],T['in_c_n'],T['in_c_0'],T['ctl_p'],T['ctl_p_n'],T['ctl_p_0'],T['ctl_c'],T['ctl_c_n'],T['ctl_c_0'],time.time()-t0))
json.dump({'%d_%s'%k:v for k,v in res.items()},open(S+'bw/seedtest.json','w'))
