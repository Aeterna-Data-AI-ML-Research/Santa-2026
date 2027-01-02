"""mkround_ind.py N STDNB HOTNB [M] : per-notebook plans for round N: independent runs of 4,400 s on M new records (4 waves of 4 in a round of about 5 h): from scratch (hi 2.6, up .34) against a start at 1.1 (up .107), engine el4.
Left out: every record that already had such runs (Kaggle round 46, bench ms7 / ms8 / ind). Read with hl/ms7kag.py N (std = from scratch, swap = start at 1.1) and hl/scr.py."""
import sys,json,random,re,glob
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd
S='/Volumes/pics/kaggle/santa/work/'; N,a,b=sys.argv[1:4]; M=int(sys.argv[4]) if len(sys.argv)>4 else 16; B=rd(S+'live/best.csv'); PR=json.load(open(S+'prio.json'))
used={m for l in list(open(S+'farm/queue.txt'))+list(open(S+'farm/farm.log',errors='replace')) if re.search('bench=(ms7|ms8|ind) ',l) for m in re.findall(r'(?:^|scored_)(\d{4})\b',l)}
for f in glob.glob(S+'plan_r*_[34].json'):
    o=json.load(open(f))
    if float(o.get('his',0))>=1 and '_r%s_'%N not in f: used|={k[-4:] for w in o['order'] for k in w}
ids=sorted(k for k in PR if PR[k]>0 and 120<=len(B[k])<=175 and k[-4:] not in used); random.seed(int(N)); random.shuffle(ids); ids=ids[:M]
for q,h,u in ((a,2.6,'.34'),(b,1.1,'.107')): json.dump(dict(his=h,los=.25,reheat=1,runs=4,eng='el4',opt={'VSA_UP':u,'A40':'99','A60':'99'},order=[ids]),open(S+'plan_r%s_%s.json'%(N,q),'w'))
print('independent runs: round',N,'notebook',a,'from scratch, notebook',b,'start at 1.1 | records',len(ids),[k[-4:] for k in ids],'| left out',len(used))
