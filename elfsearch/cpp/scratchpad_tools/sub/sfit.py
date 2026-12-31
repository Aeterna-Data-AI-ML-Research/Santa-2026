"""sfit.py SECS FILE.. : each S line (an end set of the same puzzle): how far it is from the live record and whether the fitter places it in 48 registers (hint = the record's order)."""
import sys,subprocess
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P,replay,HERE
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
B=rd(S+'live/best.csv'); secs=sys.argv[1]
for f in sys.argv[2:]:
    for l in open(f):
        a=l.split()
        if not a or a[0] not in 'SV' or len(a)<4: continue
        k=a[1]; p=P[k]; t=sorted(p.targets); v=[int(x) for x in a[3:]]; rec=[y for y in dict.fromkeys(replay(p,B[k])) if y not in p.start_set]
        vs=set(v)-p.start_set; head=[y for y in rec if y in vs]; hs=set(head); w=[*head,*[y for y in vs if y not in hs]]
        line=' '.join(map(str,[k,p.limit,len(p.starts),*p.starts,len(t),*t,len(w),*w,len(head)]))+'\n'
        o=subprocess.run([HERE+'/sched',secs,'1'],input=line,capture_output=True,text=True).stdout
        print(f.split('/')[-1],a[0],k,'size',len(w),'record',len(rec),'| new values',len(w)-len(head),'|','FITS' if o[:1]=='P' else 'does not fit, best peak '+o.split()[3],'(%s s)'%o.split()[4 if o[:1]=='P' else 4],flush=True)
