"""psefix.py SETS_FILE SET_NO SECS SEED [HI] : register repair with the ordered engine pse. A value set that is shorter than the record but does not fit
48 registers is given to pse in a valid evaluation order (the record's order first) and walked cold; pse prints a P line for every shorter program that FITS.
A fitting program is refereed and written to fit_wins.jsonl."""
import sys,json,subprocess,os,time
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp'); sys.path.insert(0,'/Volumes/pics/kaggle/santa')
from run_vsa import *
from elfsearch.core import is_valid
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; B=rd(S+'best.csv'); CPP='/Volumes/pics/kaggle/santa/elfsearch/cpp'
sets=[]
for l in open(sys.argv[1]):
    a=l.split()
    if a and a[0]=='V' and int(a[2])<len(B[a[1]]): sets.append((int(a[2]),a[1],tuple(map(int,a[3:]))))
sets=sorted(set(sets)); n,k,v=sets[int(sys.argv[2])]; p=P[k]; t=sorted(p.targets); L=p.limit
rec=[y for y in dict.fromkeys(replay(p,B[k])) if y not in p.start_set]; vs=set(v); pend=[y for y in rec if y in vs]+[y for y in v if y not in set(rec)]
have=set(p.starts); order=[]
def ok(z):
    for x in have:
        if z-x in have and z-x>0: return True
        if x-z in have or z+x in have: return True
        if x>1 and ((z%x==0 and z//x in have) or z*x in have): return True
    return False
while pend:
    i=next((i for i,z in enumerate(pend) if ok(z)),None)
    if i is None: print('no valid order: %d values left'%len(pend)); sys.exit(1)
    z=pend.pop(i); order.append(z); have.add(z)
line=' '.join(map(str,[k,L,len(p.starts),*p.starts,len(t),*t,len(order),*order]))+'\n'
hi=sys.argv[5] if len(sys.argv)>5 else '0.32'; t0=time.time()
o=subprocess.run(['nice','-n','10',CPP+'/pse',sys.argv[3],sys.argv[4],hi,'0.25',str(len(B[k]))],input=line,capture_output=True,text=True,env={**os.environ,'PSE_UP':'0'}).stdout.splitlines()
tr=[l for l in o if l[:3]=='TR ']; P_=[l for l in o if l[:2]=='P ']; print(k,'record',len(B[k]),'set',n,'| pse %.0f s, %d trace lines, %d fitting shorter programs'%(time.time()-t0,len(tr),len(P_)))
for l in tr[:2]+tr[-3:]: print('  ',l[:200])
for l in [x for x in o if x[:2] in ('E ','W ')][:4]: print('  ',l[:200])
for l in P_[-1:]:
    x=l.split('|')[1].split(); q=[[x[j],*map(int,x[j+1:j+4])] for j in range(0,len(x),4)]
    if is_valid(p,q) and len(q)<len(B[k]): open(CPP+'/fit_wins.jsonl','a').write(json.dumps({'id':k,'old':len(B[k]),'new':len(q),'p':q})+'\n'); print('FITS: program',len(q),'against record',len(B[k]),'-> fit_wins.jsonl')
    else: print('P line not valid or not shorter',len(q))
