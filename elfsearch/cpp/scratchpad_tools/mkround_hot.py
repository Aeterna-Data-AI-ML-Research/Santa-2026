"""mkround_hot.py N OLDNB NEWNB [HI UP] : per-notebook plans for round N: the same 32 records restarted from .68 (usual) and from HI (default .9, up .069), full runs of about 2,200 s (8 waves of 4). Read with hl/ms7kag.py N (std = usual, swap = hotter)."""
import sys,json
S='/Volumes/pics/kaggle/santa/work/'; N,a,b=sys.argv[1:4]; hi,up=(sys.argv[4:6] if len(sys.argv)>5 else ('0.9','.069')); O=json.load(open(S+'plan_r%s.json'%N))['order']
ids=list(dict.fromkeys(O[int(a)-1]+O[int(b)-1]))[:32]
for q,h,u in ((a,.68,'.0375'),(b,float(hi),up)): json.dump(dict(his=h,los=.25,reheat=1,runs=8,eng='el4',opt={'VSA_UP':u,'A40':'99','A60':'99'},order=[ids]),open(S+'plan_r%s_%s.json'%(N,q),'w'))
print('restart temperature: round',N,'notebook',a,'.68, notebook',b,hi,'| records',len(ids))
