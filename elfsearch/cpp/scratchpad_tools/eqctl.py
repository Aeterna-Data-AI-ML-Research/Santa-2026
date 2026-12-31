"""eqctl.py : for the puzzles whose far/mid start was at RECORD LENGTH: alternative-start runs against record-start standard reheats at the same record length (bench history, farm.log)."""
import re,json,collections
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
p1=json.load(open(S+'far_pick.json')); p2=json.load(open(S+'far2_pick.json'))
eq={k:v[0] for k,v in p1.items() if v[1]==0}; eq.update({k:v[0] for k,v in p2.items() if v[1]==0})
one={k for k,v in p1.items() if v[1]==1}|{k for k,v in p2.items() if v[1]==1}
alt=collections.defaultdict(lambda:[0,0]); rec=collections.defaultdict(lambda:collections.defaultdict(lambda:[0,0])); altL={}
for l in open(S+'farm/farm.log',errors='replace'):
    r=re.match(r'\d\d:\d\d run (scored_\d+) (\d+) end ([+-]\d+) \[([^\]]*)\]',l)
    if not r: continue
    k,L,e,o=r.group(1),int(r.group(2)),int(r.group(3)),r.group(4)
    if 'bench=far' in o:
        alt[k][0]+=1; alt[k][1]+=e<0; altL.setdefault(k,L); continue
    if 'feed=' not in o and 'up=.0375' in o and 'env=' not in o and ' wall 2' in l:
        rec[k][L][0]+=1; rec[k][L][1]+=e<0
def tab(ids,name):
    a=[0,0]; c=[0,0]; rows=[]
    for k in sorted(ids):
        if k not in alt: continue
        L=altL[k]; x=alt[k]; y=rec[k][L]
        a[0]+=x[0]; a[1]+=x[1]; c[0]+=y[0]; c[1]+=y[1]; rows.append('%s L%d alt %d/%d rec %d/%d'%(k[-4:],L,x[1],x[0],y[1],y[0]))
    print(name,'| alternative start: %d wins in %d runs (%.0f%%) | record start at that length: %d in %d (%.0f%%)'%(a[1],a[0],100*a[1]/max(1,a[0]),c[1],c[0],100*c[1]/max(1,c[0])))
    print('   '+'; '.join(rows))
tab(eq,'equal length'); tab(one,'one step longer')
