"""slack2.py SECS BIN REG ID.. : does the fitter BIN place the live record's own DISTINCT values (duplicates dropped) in REG registers, starting from the record's order?"""
import sys,subprocess
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P,replay,is_valid
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
B=rd(S+'live/best.csv'); secs,binp,reg=sys.argv[1:4]
for a in sys.argv[4:]:
    k='scored_'+a[-4:]; p=P[k]; t=sorted(p.targets); v=[y for y in dict.fromkeys(replay(p,B[k])) if y not in p.start_set]
    line=' '.join(map(str,[k,p.limit,len(p.starts),*p.starts,len(t),*t,len(v),*v,len(v)]))+'\n'
    o=subprocess.run([binp,secs,'1',reg],input=line,capture_output=True,text=True).stdout.strip(); r=o.split('|')[0]
    if o[:1]=='P':
        x=o.split('|')[1].split(); q=[[x[i],*map(int,x[i+1:i+4])] for i in range(0,len(x),4)]; r+=' valid=%s len %d'%(bool(is_valid(p,q)),len(q))
        if is_valid(p,q) and len(q)<len(B[k]): open(S+'sub/slack2_wins.txt','a').write(k+' '+__import__('json').dumps(q)+'\n'); r+=' SHORTER THAN RECORD'
    print(k,'record',len(B[k]),'distinct',len(v),'|',r,flush=True)
