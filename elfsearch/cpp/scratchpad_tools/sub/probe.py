"""probe.py FILE ids.. : can our rebuild generators regenerate each target's own chain? For every target of the record in FILE (best.csv style):
drop the values only that target needs (k of them) and ask the engine's plan generators (probe mode VSA_FX, 10 seeds) for a plan with at most k new values.
Prints per record: targets by k, how many were regenerated at least once (a different plan of <= k values, or the dropped chain found again)."""
import sys,subprocess,os,collections
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
from lns import derive
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
B=rd(sys.argv[1]); SEEDS=int(os.environ.get('SEEDS',10))
ENV={**os.environ,'VSA_NM':'600','VSA_UP':'0','VSA_K1':'100','VSA_RL':'0','VSA_MS':'100','VSA_H':'100'}
for a in sys.argv[2:]:
    k='scored_'+a[-4:]; p=P[k]; order,par=derive(p,B[k]); t=sorted(set(p.targets))
    line=' '.join(map(str,[k,p.limit,len(p.starts),*p.starts,len(t),*t,len(order),*order]))+'\n'
    res={}
    for T in t:
        if T in p.start_set: continue
        acc=[];redis=0;k0=None;nh=0
        for sd in range(SEEDS):
            o=subprocess.run([S+'sub/vprobe4','1',str(sd+1),'0.3','0.3','.8',str(len(order)),'10','0'],input=line,capture_output=True,text=True,env={**ENV,'VSA_FX':str(T)}).stdout
            for l in o.splitlines():
                if l[:3]=='PH ': f=l.split(); nh+=int(f[3]); redis+=('99' in f[5:])
                if l[:3]=='PA ': f=l.split(); k0=int(f[1]); acc.append(int(f[2]))
        res[T]=(k0,[m for m in acc if m>=0],redis,nh)
    by=collections.defaultdict(lambda:[0,0,0,0])
    for T,(k0,acc,redis,nh) in res.items():
        if k0 is None: continue
        g=by[min(k0,6)]; g[0]+=1; g[1]+=bool(acc) or redis>0; g[2]+=bool(acc and min(acc)<k0); g[3]+=bool(acc)
    print(a,'record',len(order),'| by own chain length k (6 = 6+): targets / regenerated at all / by a different plan / by a SHORTER plan:',' '.join('k%d: %d/%d/%d/%d'%(kk,v[0],v[1],v[3],v[2]) for kk,v in sorted(by.items())),flush=True)
    lost=[(T.bit_length(),res[T][0]) for T in res if res[T][0] and res[T][0]>=1 and not res[T][1] and not res[T][2]]
    print('    never regenerated (bits, k):',sorted(lost),flush=True)
