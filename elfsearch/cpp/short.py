"""short.py WORKERS SECS RUNS ids arms : distribution of final lengths of short puzzles from rough starts; arm = bin@kind@hi@lo@rb@CL@CAP"""
import sys,collections,random,time
from concurrent.futures import ThreadPoolExecutor
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; W,secs,R=int(sys.argv[1]),float(sys.argv[2]),int(sys.argv[3]); ids=['scored_'+x for x in sys.argv[4].split(',')]; arms=sys.argv[5:]
B=rd(S+'best.csv'); RG=json.load(open(S+'rough.json')); LG=json.load(open(S+'lineage.json')); PL=json.load(open(S+'pool.json')); G={g[0]:g[2] for g in json.load(open(S+'gaps.json'))}; out=open('short_wins.txt','a')
def go(j):
    a,k,s=j; b,kind,hi,lo,rb,cl,cap,*xx=a.split('@'); r=random.Random(f'{k}{s}'); src=[x[2] for x in LG.get(k,[])][:2] if kind=='lin' else RG.get(k,[]) if kind=='rough' else PL[k] if kind=='pool' else []
    v=r.choice(src) if src else [x for x in dict.fromkeys(replay(P[k],B[k])) if x not in P[k].start_set]
    o=launch_x(P[k],v,[],secs,7000+s+int(os.environ.get('SEED','0')),float(hi),float(lo),float(rb),len(B[k]),10,0,b,{'VSA_NM':'600','VSA_CL':cl,'VSA_CAP':cap,**dict(x.split('=') for x in xx)}).stdout.read().split('\n')
    for x in o:
        if x[:2]=='V ' and int(x.split()[2])<len(B[k]): out.write(x+'\n'); out.flush()
    e=[x for x in o if x[:1]=='E'][-1].split(); return a,k,int(e[e.index('min')+1]),len(v)
with ThreadPoolExecutor(W) as ex: Z=list(ex.map(go,[(a,k,s) for s in range(R) for k in ids for a in arms]))
for k in ids:
    print(k,'best',len(B[k]),'known',G.get(k),'targets',len(P[k].targets),'rough starts',[len(x) for x in RG.get(k,[])])
    for a in arms: print('   ',a,sorted(collections.Counter(z[2] for z in Z if z[0]==a and z[1]==k).items()))
import statistics as st
E={a:[100*(z[2]/len(B[z[1]])-1) for z in Z if z[0]==a] for a in arms}; f=E[arms[0]]
for a in arms: d=[x-y for x,y in zip(E[a],f)]; print('%-60s excess %.2f%% vs first %.2f +- %.2f'%(a,st.mean(E[a]),st.mean(d),(st.stdev(d)/len(d)**.5 if len(d)>1 else 0)),[round(x,1) for x in E[a]])
