"""Merge refereed wins from a jsonl file into live/best.csv (atomic; repeated once in case the local hunter wrote meanwhile)."""
import sys,json,csv,os,time
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'
W=[json.loads(l) for l in open(sys.argv[1]) if l.strip()] if os.path.exists(sys.argv[1]) else []
W=[w for w in W if w['id'] in P and is_valid(P[w['id']],w['p'])]
for r in range(2):
    cur=rd(S+'best.csv'); n=0
    for w in W:
        k,p=w['id'],w['p']
        if len(p)<len(cur[k]):
            if r==0: open(HERE+'/wins.jsonl','a').write(json.dumps({'id':k,'old':len(cur[k]),'new':len(p),'p':p})+'\n'); print('kaggle win',k,len(cur[k]),'->',len(p))
            cur[k]=p; n+=1
    if n:
        t=S+'best.tmp2'
        with open(t,'w',newline='') as h: c=csv.writer(h); c.writerow(['id','program']); [c.writerow([i,json.dumps(cur[i],separators=(',',':'))]) for i in P]
        os.replace(t,S+'best.csv')
    time.sleep(2)
print('valid wins in file',len(W),'total now',sum(map(len,rd(S+'best.csv').values())))
