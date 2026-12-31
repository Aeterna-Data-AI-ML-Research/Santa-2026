"""seedtime.py : how fast and how reliably does a winning seed pay? The seeds that led to a win in bw/seedtest.json, pinned again, cold anneal of 3 / 6 / 12 / 20 s, three random seeds each."""
import sys,json,os,subprocess,collections
from concurrent.futures import ThreadPoolExecutor
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
E=json.load(open(S+'essence3.json')); T=json.load(open(S+'bw/seedtest.json')); jobs=[]
CE={'VSA_NM':'600','VSA_STAGE':'1','VSA_UP':'.0375','VSA_PW':'2','VSA_RL':'0','VSA_TR':'1'}
for pi,e in enumerate(E):
    k,fd=e[0],e[1]; t=open(S+'farm/feeds/'+fd+'.txt').read().split(); L=int(t[1]); ns=int(t[2]); st=[int(x) for x in t[3:3+ns]]; nt=int(t[3+ns]); tg=[int(x) for x in t[4+ns:4+ns+nt]]; nv=int(t[4+ns+nt]); A=[int(x) for x in t[5+ns+nt:5+ns+nt+nv]]
    for r in sorted({x[1] for x in T.get('%d_%s'%(pi,k),[]) if x[0]=='in' and x[3]<0}):
        line=' '.join(map(str,[k,L,ns]+st+[nt+1]+tg+[r]+[nv+1]+A+[r]))+'\n'
        for secs in (3,6,12,20):
            for sd in (1,2,3): jobs.append((pi,k,r,secs,sd,line,nv,ns))
def one(j):
    pi,k,r,secs,sd,line,nv,ns=j; n=nv+ns+61; w=3 if n<=192 else 4 if n<=256 else 5
    o=subprocess.run(['nice','-n','10',S+'bw/vkick%d'%w,str(secs),str(sd),'0.35','0.25','.8',str(nv+1),'10','0'],input=line,capture_output=True,text=True,env={**os.environ,**CE}).stdout.splitlines()
    return (pi,k,r,secs,min([nv+1]+[int(l.split()[2]) for l in o if l[:2]=='V '])-nv)
R=collections.defaultdict(list)
with ThreadPoolExecutor(3) as ex:
    for pi,k,r,secs,d in ex.map(one,jobs): R[(pi,k,r)].append((secs,d))
tot=collections.Counter()
for (pi,k,r),v in sorted(R.items()):
    s=' '.join('%2d s: %d of 3'%(T_,sum(1 for a,d in v if a==T_ and d<0)) for T_ in (3,6,12,20)); print('%2d %s seed %-14d | wins %s'%(pi,k[-4:],r,s))
    for a,d in v: tot[a]+=d<0; tot[(a,'n')]+=1
print('all seeds: '+' | '.join('%d s: %d of %d'%(a,tot[a],tot[(a,'n')]) for a in (3,6,12,20)))
