"""slack.py SECS ID.. : fewest registers the fitter reaches for the live record's own value set, starting from the record's own order (hint = all values)."""
import sys,subprocess
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P,replay,HERE
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
B=rd(S+'live/best.csv'); secs=sys.argv[1]
for a in sys.argv[2:]:
    k='scored_'+a[-4:]; p=P[k]; t=sorted(p.targets); v=[y for y in dict.fromkeys(replay(p,B[k])) if y not in p.start_set]
    line=' '.join(map(str,[k,p.limit,len(p.starts),*p.starts,len(t),*t,len(v),*v,len(v)]))+'\n'; res=[]
    for reg in (47,46,45,44):
        o=subprocess.run([HERE+'/sched',secs,'1',str(reg)],input=line,capture_output=True,text=True).stdout
        res.append('%d: %s'%(reg,'fits' if o[:1]=='P' else 'no (best %s)'%o.split()[3]))
        if o[:1]!='P': break
    print(k,len(v),'values |',' | '.join(res),flush=True)
