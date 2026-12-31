"""seedscan.py SECS ID.. [minuse=1] [max=400] [sample=N] [feed=NAME] [par=3] [hi=0.35] : SEED SCAN. Every candidate seed of the start program (a value one step from two of its
values) with at least `minuse` one-step uses (see seedrank.py), most uses first, is added to the program and pinned (given to the engine as one more target); then a
cold anneal hi -> 0.25 of SECS seconds. A set at least one value shorter than the start, the seed included, is a win: its V line goes to bw/kick_wins.txt
(bw/takewin.py fits and merges). Start = the live record, or farm/feeds/NAME.txt with feed=NAME (one puzzle)."""
import sys,os,subprocess,time,json,collections
from concurrent.futures import ThreadPoolExecutor
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
sys.path.insert(0,S); sys.path.insert(0,S+'bw'); sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P,feed
from seedrank_lib import score
X=dict(a.split('=') for a in sys.argv[2:] if '=' in a); secs=sys.argv[1]; ids=['scored_'+a[-4:] for a in sys.argv[2:] if '=' not in a]; B=rd(os.environ.get('BEST',S+'live/best.csv'))      # BEST: another table of start programs
MINU=int(X.get('minuse',1)); MAXC=int(X.get('max',400)); HI=X.get('hi','0.35')
CE={'VSA_NM':'600','VSA_STAGE':'1','VSA_UP':'.0375','VSA_PW':'2','VSA_RL':'0','VSA_TR':'1'}
for k in ids:
    t=(open(S+'farm/feeds/'+X['feed']+'.txt').read() if 'feed' in X else feed(P[k],B[k])).split(); L=int(t[1]); ns=int(t[2]); st=[int(x) for x in t[3:3+ns]]; nt=int(t[3+ns]); tg=[int(x) for x in t[4+ns:4+ns+nt]]; nv=int(t[4+ns+nt]); A=[int(x) for x in t[5+ns+nt:5+ns+nt+nv]]
    t0=time.time(); U=score(A,set(st),set(tg),L); C=sorted((c for c,u in U.items() if u[0]>=MINU),key=lambda c:(-U[c][0],-U[c][1],c))[:MAXC]; C=sorted(__import__('random').Random(1).sample(C,min(len(C),int(X['sample']))),key=lambda c:(-U[c][0],-U[c][1],c)) if 'sample' in X else C; n=nv+ns+61; w=3 if n<=192 else 4 if n<=256 else 5
    print('%s size %d | candidates %d, with %d+ uses %d, scanned %d (uses %d..%d) | scoring %.0f s'%(k[-4:],nv,len(U),MINU,sum(1 for u in U.values() if u[0]>=MINU),len(C),U[C[0]][0] if C else 0,U[C[-1]][0] if C else 0,time.time()-t0),flush=True)
    def one(c):
        line=' '.join(map(str,[k,L,ns]+st+[nt+1]+tg+[c]+[nv+1]+A+[c]))+'\n'
        o=subprocess.run(['nice','-n','10',S+'bw/vkick%d'%w,secs,'1',HI,'0.25','.8',str(nv+1),'10','0'],input=line,capture_output=True,text=True,env={**os.environ,**CE}).stdout.splitlines()
        v=[l for l in o if l[:2]=='V ']; best=min([nv+1]+[int(l.split()[2]) for l in v]); return c,best-nv,[l for l in v if int(l.split()[2])<nv]
    res=collections.Counter(); wins=[]
    with ThreadPoolExecutor(int(X.get('par',3))) as ex:
        for i,(c,d,v) in enumerate(ex.map(one,C)):
            res['shorter' if d<0 else 'level' if d==0 else 'seed stays (+1)']+=1
            if d<0:
                wins.append((c,U[c][0],i+1,d)); open(S+'bw/kick_wins.txt','a').write('\n'.join(v)+'\n'); print('   WIN %s seed %d (uses %d, place %d): %+d'%(k[-4:],c,U[c][0],i+1,d),flush=True)
    print('%s done: %s | wins %d | %.0f s wall, %.1f CPU-h'%(k[-4:],dict(res),len(wins),time.time()-t0,len(C)*float(secs)/3600),flush=True)
    open(S+'bw/seedscan.jsonl','a').write(json.dumps({'id':k,'nv':nv,'secs':secs,'feed':X.get('feed'),'scanned':len(C),'res':dict(res),'wins':wins})+'\n')
