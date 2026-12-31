"""fitlong.py SETS_FILE SECS [SEED] : every set of the file that is shorter than the live record goes through the register fitter with a long time limit,
one at a time, shortest sets first; the first that fits 48 registers is written to fit_wins.jsonl (same format as fit.py) and the run stops."""
import sys,json,subprocess,os,time
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp'); sys.path.insert(0,'/Volumes/pics/kaggle/santa')
from run_vsa import *
from elfsearch.core import is_valid
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; B=rd(S+'best.csv'); CPP='/Volumes/pics/kaggle/santa/elfsearch/cpp'
secs=sys.argv[2]; seed=sys.argv[3] if len(sys.argv)>3 else '1'; sets=[]
for l in open(sys.argv[1]):
    a=l.split()
    if a and a[0]=='V' and int(a[2])<len(B[a[1]]): sets.append((int(a[2]),a[1],tuple(map(int,a[3:]))))
sets=sorted(set(sets)); print(len(sets),'sets shorter than the record',[(n,sum(1 for s in sets if s[0]==n)) for n in sorted({s[0] for s in sets})],flush=True)
ONLY=[int(x) for x in os.environ['ONLY'].split(',')] if os.environ.get('ONLY') else None      # ONLY=18,1 : only these sets (numbers of the survey)
for i,(n,k,v) in enumerate(sets):
    if ONLY and i not in ONLY: continue
    p=P[k]; t=sorted(p.targets); rec=[y for y in dict.fromkeys(replay(p,B[k])) if y not in p.start_set]; vs=set(v); head=[y for y in rec if y in vs]; hs=set(head); v2=[*head,*[y for y in v if y not in hs]]
    t0=time.time(); o=subprocess.run(['nice','-n','10',CPP+'/sched',secs,seed],input=' '.join(map(str,[k,p.limit,len(p.starts),*p.starts,len(t),*t,len(v2),*v2,len(head)]))+'\n',capture_output=True,text=True).stdout
    if o[:1]!='P': print('set %d (%d values, %d shared with the record): %s  %.0f s'%(i,n,len(head),o.strip()[:60],time.time()-t0),flush=True); continue
    x=o.split('|')[1].split(); q=[[x[j],*map(int,x[j+1:j+4])] for j in range(0,len(x),4)]
    if is_valid(p,q) and len(q)<len(B[k]):
        open(CPP+'/fit_wins.jsonl','a').write(json.dumps({'id':k,'old':len(B[k]),'new':len(q),'p':q})+'\n'); print('FITS: set %d, program %d against record %d, written to fit_wins.jsonl'%(i,len(q),len(B[k])),flush=True); break
    print('set',i,'fitted but the program is not valid or not shorter',len(q),flush=True)
