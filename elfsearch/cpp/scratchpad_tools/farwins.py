"""farwins.py : per winning far-start run (batches far, far2): puzzle, arm, share and extra length of the start, and the end."""
import re,json
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
p1=json.load(open(S+'far_pick.json')); p2=json.load(open(S+'far2_pick.json'))
import collections; A=collections.defaultdict(lambda:[0,0,set(),set()])
for l in open(S+'farm/farm.log',errors='replace'):
    r=re.match(r'\d\d:\d\d run (scored_\d+) (\d+) end ([+-]\d+) \[([^\]]*)\]',l)
    if not r or 'bench=far' not in r.group(4): continue
    k,L,e,o=r.group(1),int(r.group(2)),int(r.group(3)),r.group(4); arm=re.search(r'arm=(\w+)',o).group(1); b2='bench=far2' in o
    sh,d=(p2[k][0],p2[k][1]) if b2 else (p1[k][0],p1[k][1]); key=('far2 ' if b2 else 'far  ')+arm
    A[key][0]+=1; A[key][1]+=e<0; A[key][2].add(k)
    if e<0: A[key][3].add(k); print('  win %s start %d steps (record %d, +%d) share %.0f%% end %+d  [%s]'%(k[-4:],L,L-d if b2 else L,d,100*sh,e,key))
for key in sorted(A): n,w,P,Wp=A[key]; print('%-10s runs %3d winning runs %2d (%.0f%%) | puzzles %2d improved %2d'%(key,n,w,100*w/max(1,n),len(P),len(Wp)))
