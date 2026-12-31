"""pol2one.py ID.. : two-step polish (equal-length rebuilds and swaps, then strict) of whole live records, locally; prints the engine's summary lines"""
import sys,subprocess,os,time
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
from lns import derive
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
B=rd(S+'live/best.csv'); ENV={**os.environ,'VSA_NM':'1200','VSA_UP':'0','VSA_RL':'0','VSA_MS':'100','VSA_H':'100','VSA_DP':'100','VSA_FR':'1','VSA_DW':'100','VSA_DQ':'100','VSA_K1':'100','VSA_POLISH':'2','VSA_POLISH2':'300','VSA_POLISH3':'1','VSA_PT':os.environ.get('PT','600')}
for a in sys.argv[1:]:
    k='scored_'+a; p=P[k]; order,par=derive(p,B[k]); t=sorted(set(p.targets)); n=len(order)+len(p.starts)+60; w=3 if n<=192 else 4 if n<=256 else 5 if n<=320 else 6 if n<=384 else 7
    line=' '.join(map(str,[k,p.limit,len(p.starts),*p.starts,len(t),*t,len(order),*order]))+'\n'; t0=time.time()
    o=subprocess.run(['nice','-n','10',S+'sub/vpol%d'%w,'1','1','0.3','0.3','.8',str(len(order)),'10','0'],input=line,capture_output=True,text=True,env=ENV).stdout.splitlines()
    for l in o:
        if l[:2] in ('PF','PG','P2','P3') or l[:2]=='V ': print(l[:230],flush=True)
    print(a,'program',len(B[k]),'values',len(order),'wall %.0f s'%(time.time()-t0),flush=True)
