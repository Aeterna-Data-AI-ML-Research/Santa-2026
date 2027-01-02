"""mkround_scratch.py N STDNB SWAPNB [M] : per-notebook plans for round N: the same M records from scratch (hi 2.6, up .34, engine el4) without and with the swap of shared numbers (as bench ms7, other puzzles).
Runs are 4,400 s on 4 cores: 4 waves in a round of about 5 h, M = 16. Read with hl/ms7kag.py N."""
import sys,json,random,re
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd
S='/Volumes/pics/kaggle/santa/work/'; N,a,b=sys.argv[1:4]; M=int(sys.argv[4]) if len(sys.argv)>4 else 16; B=rd(S+'live/best.csv'); PR=json.load(open(S+'prio.json'))
used={m for l in list(open(S+'farm/queue.txt'))+list(open(S+'farm/farm.log',errors='replace')) if 'bench=ms7 ' in l for m in re.findall(r'(?:^|scored_)(\d{4})\b',l)}
ids=sorted(k for k in PR if PR[k]>0 and 120<=len(B[k])<=175 and k[-4:] not in used); random.seed(int(N)); random.shuffle(ids); ids=ids[:M]
opt={'VSA_UP':'.34','A40':'99','A60':'99'}; p=dict(his=2.6,los=.25,reheat=1,runs=4,eng='el4')
for q,o in ((a,opt),(b,dict(opt,VSA_PM='25',VSA_ME='12'))): json.dump(dict(p,opt=o,order=[ids]),open(S+'plan_r%s_%s.json'%(N,q),'w'))
print('from scratch: round',N,'notebooks',a,'std',b,'swap | records',len(ids),[k[-4:] for k in ids],'| left out as on the bench',len(used))
