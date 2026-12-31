"""uq.py SECS ids.. : union-quench probe (29 Dec). For each stored end set E of a puzzle within +3 of the record R: start the engine from R u E at the final
temperature only (0.25 -> 0.25, SECS CPU s) and see whether a set shorter than the record drops out. Control: the same quench from R alone.
Idea: two equal-size solutions that differ in two independent regions can be recombined into a shorter one; heating the union (xover.py, negative) destroys that."""
import sys,json,glob,subprocess,os,time
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P,replay
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; D='/Volumes/pics/kaggle/santa/elfsearch/cpp/'
B=rd(S+'live/best.csv'); secs=sys.argv[1]; ENV={**os.environ,'VSA_NM':'600','VSA_STAGE':'1','VSA_UP':'.0375','VSA_PW':'2','VSA_RL':'0','VSA_TR':'1'}
def run(k,vals,seed,hi='0.25'):
    p=P[k]; t=sorted(set(p.targets)); n=len(vals)+len(p.starts)+60; w=3 if n<=192 else 4 if n<=256 else 5 if n<=320 else 6 if n<=384 else 7
    line=' '.join(map(str,[k,p.limit,len(p.starts),*p.starts,len(t),*t,len(vals),*vals]))+'\n'
    o=subprocess.run(['nice','-n','10',D+'vslow%d'%w,secs,str(seed),hi,'0.25','.8',str(len(B[k])),'10','0'],input=line,capture_output=True,text=True,env=ENV).stdout.splitlines()
    v=[l.split() for l in o if l[:2]=='V ']; s=[l.split() for l in o if l[:2]=='S ']; bad=any(l[:3]=='BAD' for l in o)
    return (min(int(x[2]) for x in v) if v else None),(int(s[-1][2]) if s else None),bad,(min(v,key=lambda x:int(x[2])) if v else None)
for a in sys.argv[2:]:
    k='scored_'+a[-4:]; p=P[k]; R=[y for y in dict.fromkeys(replay(p,B[k])) if y not in p.start_set]; b=len(B[k]); Rs=set(R); E=[]
    for f in glob.glob(S+'live/*ends*.jsonl'):
        for l in open(f):
            try: d=json.loads(l)
            except Exception: continue
            if d.get('id')==k and 'vals' in d:
                e=[y for y in d['vals'] if y not in p.start_set and 0<y<=p.limit]
                if len(e)<=b+3 and set(e)!=Rs and all(set(e)!=set(x) for x in E): E.append(e)
    E.sort(key=len); E=E[:int(os.environ.get('MAXE',12))]
    c=run(k,R,1); print(a,'record',b,'| control from the record alone: shorter',c[0],'end',c[1],flush=True); wins=0
    for i,e in enumerate(E):
        new=[y for y in e if y not in Rs]; r=run(k,R+new,10+i); wins+=r[0] is not None
        print(a,'  union with end set %d (size %+d, %d other values, union %d): shorter %s end %s%s'%(i,len(e)-b,len(new),len(R)+len(new),r[0],r[1],' BAD' if r[2] else ''),flush=True)
        if r[3]: open(S+'sub/uq_sets.txt','a').write(' '.join(r[3])+'\n')
    print(a,'=> %d of %d unions gave a shorter set'%(wins,len(E)),flush=True)
