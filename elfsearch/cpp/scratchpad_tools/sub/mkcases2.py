"""mkcases.py OUT FILE.. : every V line of the given files that is shorter than the live record, as a stdin line for the register fitter (values shared with the record first, in the record's own order, and their count last = the hint)."""
import sys
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P,replay
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
B=rd(S+'live/best.csv'); out=open(sys.argv[1],'w'); n=0; seen=set()
for f in sys.argv[2:]:
    for l in open(f):
        a=l.split()
        if not a or a[0] not in 'SV' or len(a)<4 or int(a[2])>len(B[a[1]]): continue
        k=a[1]; p=P[k]; t=sorted(p.targets); v=[int(x) for x in a[3:]]; key=(k,tuple(sorted(v)))
        if key in seen: continue
        seen.add(key); rec=[y for y in dict.fromkeys(replay(p,B[k])) if y not in p.start_set]; vs=set(v)-p.start_set; head=[y for y in rec if y in vs]; hs=set(head); w=[*head,*[y for y in v if y in vs and y not in hs]]
        out.write(' '.join(map(str,[k,p.limit,len(p.starts),*p.starts,len(t),*t,len(w),*w,len(head)]))+'\n'); n+=1
print(n,'cases')
