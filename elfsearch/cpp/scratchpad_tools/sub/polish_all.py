"""polish_all.py OUT [PASSES] [ids..] : polish pass over the live records. For every value of a record the rebuild move is asked, with every plan generator at full dose
(deep, weighted and product scans included), for a rebuild with strictly fewer new values than the value's private chain. Shorter sets go to OUT as V lines (fit.py places and referees them)."""
import sys,subprocess,os,time
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
from lns import derive
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
out=sys.argv[1]; passes=sys.argv[2] if len(sys.argv)>2 else '2'; ids=['scored_'+x for x in sys.argv[3:]]
B=rd(S+'live/best.csv'); ENV={**os.environ,'VSA_NM':'1200','VSA_UP':'0','VSA_RL':'0','VSA_MS':'100','VSA_H':'100','VSA_DP':'100','VSA_FR':'1','VSA_DW':'100','VSA_DQ':'100','VSA_POLISH':passes}
t0=time.time(); nw=0; nr=0; done=0
for k in (ids or sorted(B)):
    p=P[k]; order,par=derive(p,B[k]); t=sorted(set(p.targets)); n=len(order)+len(p.starts)+60; w=3 if n<=192 else 4 if n<=256 else 5 if n<=320 else 6 if n<=384 else 7
    if n>440: continue
    line=' '.join(map(str,[k,p.limit,len(p.starts),*p.starts,len(t),*t,len(order),*order]))+'\n'
    o=subprocess.run(['nice','-n','10',S+'sub/vpol%d'%w,'1',str(done+1),'0.3','0.3','.8',str(len(order)),'10','0'],input=line,capture_output=True,text=True,env=ENV).stdout.splitlines()
    done+=1
    for l in o:
        f=l.split()
        if f and f[0]=='V' and int(f[2])<len(B[k]): open(out,'a').write(l+'\n'); nw+=1; print('WIN',k,len(B[k]),'->',f[2],flush=True)
        if f and f[0]=='PE': nr+=int(f[7])
        if f and f[0]=='BAD': print('BAD',k,flush=True)
    if done%100==0: print('%d puzzles, %d rebuilds, %d shorter sets, %.0f s'%(done,nr,nw,time.time()-t0),flush=True)
print('done: %d puzzles, %d rebuilds, %d shorter sets, %.0f s'%(done,nr,nw,time.time()-t0))
