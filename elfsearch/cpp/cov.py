"""cov.py N : coverage of the rebuild search. For the best programs, is every existing private chain found again? Prints the share found by chain length, and the shapes that are missed."""
import sys,json,random,subprocess,os,collections
from concurrent.futures import ThreadPoolExecutor
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; B=rd(S+'best.csv'); BIN=os.environ.get('BIN','vsc'); random.seed(int(os.environ.get('SEED','1')))
def shape(p,K,chain,x):   # formula of x over known values K using the chain values
    K=set(K); need=set(chain)|{x}; F={}; left=need
    while left:
        done=False
        for z in sorted(left):
            for a in list(K):
                for o,b in (('+',z-a),('-',a-z),('*',z//a if a>1 and z%a==0 else 0),('/',a//z if z>1 and a%z==0 else 0),('r',a+z)):
                    if b>0 and b in K and not(o=='*' and b==1):
                        fa=F.get(a,'k'); fb=F.get(b,'k'); o2='-' if o=='r' else o
                        if o=='r': fa,fb=fb,fa
                        if o2 in '+*' and len(fa)<len(fb): fa,fb=fb,fa
                        F[z]=f'({fa}{o2}{fb})'; done=True; break
                if done: break
            if done: K.add(z); left=left-{z}; break
        if not done: return '?'
    return F[x]
def go(k):
    p=P[k]; vs=[x for x in dict.fromkeys(replay(p,B[k])) if x not in p.start_set]; s=starts_of(p); t=list(p.targets); w=min(5,max(2,(len(vs)+len(s)+60+63)//64))
    inp=' '.join(map(str,[k,p.limit,len(s),*s,len(t),*t,len(vs),*vs,0]))+'\n'
    o=subprocess.run(['nice','-n','15',f'./{BIN}{w}','5','7','.3','.08','.8',str(len(vs)),'10','0'],input=inp,capture_output=True,text=True,env={**os.environ,'VSA_NM':os.environ.get('NM','600'),'VSA_COV':os.environ.get('TRIES','6'),'VSA_UP':'0'}).stdout
    r=[]; tm=0
    for l in o.split('\n'):
        if l[:4]=='COVS' and os.environ.get('SHOW'): print(k[-4:],l[5:])
        if l[:5]=='COVT ': tm=float(l.split()[1]); print('remainder search %.2f ms'%(1000*float(l.split()[3])/max(1,int(l.split()[2])))) if random.random()<.04 else None
        elif l[:4]=='COV ':
            a,c,d=l.split('|'); a=a.split(); c=list(map(int,c.split())); d=set(map(int,d.split())); x=int(a[2]); K=(set(vs)|set(s))-set(c)-{x}-d; r.append((k,x,int(a[3]),int(a[4]),int(a[5]),'' if int(a[4]) else shape(p,K,c,x)))
    return r,tm
if __name__=='__main__':
    ks=[k for k in B if 110<=len(B[k])<=200]; ks=random.sample(ks,int(sys.argv[1])); C=collections.Counter(); F=collections.Counter(); Q=collections.Counter(); M=collections.defaultdict(collections.Counter); A=collections.Counter(); T=0
    with ThreadPoolExecutor(4) as ex:
        for r,tm in ex.map(go,ks):
            T+=tm
            for k,x,n,f,mn,sh in r: n=min(n,8); C[n]+=1; F[n]+=f>0; Q[n]+=f; A[n]+=mn<=n or f>0; M[n][sh]+=f==0
    print(len(ks),'puzzles, CPU s %.1f, ms per search %.2f'%(T,1000*T/int(os.environ.get('TRIES','6'))/max(1,sum(C.values()))))
    for n in sorted(C): print('chain',n,'cases',C[n],'found again %.0f%% (per try %.0f%%)'%(100*F[n]/C[n],100*Q[n]/int(os.environ.get('TRIES','6'))/C[n]),'any plan as short: %.0f%%'%(100*A[n]/C[n]),'| missed:',[m for m in M[n].most_common(int(os.environ.get('TOP','9'))) if m[1]])
