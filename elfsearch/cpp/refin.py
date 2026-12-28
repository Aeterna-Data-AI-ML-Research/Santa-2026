"""refin.py OUT_SETS [MAXC=3] [SEED=1] ids.. | all : re-derive single values of the live records by short chains (refin.cpp); shorter value sets go to OUT_SETS as V lines"""
import sys,subprocess,os
from run_vsa import P,rd
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; B=rd(S+'best.csv')
a=sys.argv[2:]; maxc=a.pop(0) if a and a[0].isdigit() and len(a[0])==1 else '3'; seed=a.pop(0) if a and a[0].isdigit() and len(a[0])<4 else '1'
ids=sorted(B) if a==['all'] else ['scored_'+x[-4:] for x in a]
def line(k):
    p=P[k]; regs=list(p.starts)+[None]*(48-len(p.starts)); o=[]
    for op,x,y,d in B[k]:
        u,w=regs[x],regs[y]; regs[d]={'+':u+w,'-':u-w,'*':u*w}.get(op) if op!='/' else u//w; o+=[op,u,w]
    t=sorted(p.targets); return ' '.join(map(str,[k,p.limit,len(p.starts),*p.starts,len(t),*t,len(B[k]),*o]))+'\n'
q=subprocess.Popen(['nice','-n','15',os.path.dirname(os.path.abspath(__file__))+'/refin',maxc,seed,os.environ.get('SECS','0')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
import threading
threading.Thread(target=lambda:(q.stdin.write(''.join(line(k) for k in ids)),q.stdin.close())).start()
out=open(sys.argv[1],'a'); n=w=0
for l in q.stdout:
    if l[:2]=='V ': out.write(l); out.flush()
    elif l[:2]=='R ':
        _,k,old,new,ps,secs=l.split(); n+=1
        if int(new)<int(old): w+=1; print('shorter',k,old,'->',new,flush=True)
        elif len(ids)<=12: print(k,old,'no change',secs,'s',flush=True)
print('done',n,'puzzles',w,'shorter',flush=True)
