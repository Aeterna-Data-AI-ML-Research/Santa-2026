"""pol5all.py OUT [ID..] : equal-cost elimination of shared values (a base value and what only it needs are replaced by as many other values, the value itself banned), each such state polished strictly; shorter sets to OUT as V lines"""
import sys,subprocess,os,time
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
from lns import derive
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
B=rd(S+'live/best.csv'); out=sys.argv[1]
ENV={**os.environ,'VSA_NM':'1200','VSA_UP':'0','VSA_RL':'0','VSA_MS':'100','VSA_H':'100','VSA_DP':'100','VSA_FR':'1','VSA_DW':'100','VSA_DQ':'100','VSA_K1':'100','VSA_POLISH':'2','VSA_POLISH4':os.environ.get('PASSES','1'),'VSA_PT':'120','VSA_EQ':'1'}
t0=time.time(); st=[0,0,0,0,0]; nw=0; done=0; IDS=['scored_'+a for a in sys.argv[2:]] or sorted(B)
for k in IDS:
    p=P[k]; order,par=derive(p,B[k]); t=sorted(set(p.targets)); n=len(order)+len(p.starts)+60; w=3 if n<=192 else 4 if n<=256 else 5 if n<=320 else 6 if n<=384 else 7
    if n>440: continue
    line=' '.join(map(str,[k,p.limit,len(p.starts),*p.starts,len(t),*t,len(order),*order]))+'\n'
    o=subprocess.run(['nice','-n','10',S+'sub/veq%d'%w,'1',str(done+1),'0.3','0.3','.8',str(len(order)),'10','0'],input=line,capture_output=True,text=True,env=ENV).stdout.splitlines(); done+=1
    for l in o:
        f=l.split()
        if f and f[0]=='V' and int(f[2])<len(B[k]): open(out,'a').write(l+'\n'); nw+=1; print('WIN',k,len(B[k]),'->',f[2],flush=True)
        if f and f[0]=='PH': st[0]+=int(f[f.index('tried')+1].rstrip(',')); st[1]+=int(f[f.index('wins')+1].rstrip(',')); st[2]+=1 if 'limit' in l else 0; st[3]+=int(f[f.index('replacements')+1].rstrip(',')); st[4]+=int(f[-1])
        if f and f[0] in ('P2','P3','P4'): print(l,flush=True)
    if done%50==0 or len(IDS)<20: print('%d puzzles, eliminations tried %d, equal-cost replacements found %d, shorter after polish %d, shorter in all %d; shorter sets written %d; time limit hit %d; %.0f s'%(done,st[0],st[3],st[4],st[1],nw,st[2],time.time()-t0),flush=True)
print('done %d puzzles, eliminations tried %d, equal-cost replacements found %d, shorter after polish %d, shorter in all %d; shorter sets written %d; %.0f s'%(done,st[0],st[3],st[4],st[1],nw,time.time()-t0))
