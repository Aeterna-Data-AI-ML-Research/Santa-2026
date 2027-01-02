"""dread.py BENCH CTL : distance test from farm.log: helper values of the start replaced at half time and at the end (D), mean shrunk length above the start (L), search steps; paired with the control per puzzle"""
import re,sys,collections,statistics as st
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; T=collections.defaultdict(list)
for l in open(S+'farm/farm.log'):
    if ' x scored_' not in l or 'bench=%s '%sys.argv[1] not in l: continue
    m=re.search(r'E (scored_\d+) start (\d+) end (\d+) best \d+ D (\d+) (\d+) of (\d+) L ([\d.]+)',l)
    if m: T[re.search(r'arm=(\w+)',l)[1],m[1]].append((int(m[4])/int(m[6])*100,int(m[5])/int(m[6])*100,float(m[7])-int(m[2])))
c=sys.argv[2]; av=lambda v:[st.mean(x) for x in zip(*v)]
for a in sorted({x for x,_ in T},key=lambda a:a!=c):
    P=[(av(T[a,k]),av(T[c,k])) for x,k in T if x==a and (c,k) in T]
    if len(P)<2: continue
    d=[[p[i]-q[i] for p,q in P] for i in range(3)]; e=lambda v:st.stdev(v)/len(v)**.5
    print('%-5s n %3d replaced %% half %.1f end %.1f length %+.2f | against %s: half %+.1f +- %.1f end %+.1f +- %.1f length %+.2f +- %.2f'%(a,len(P),*[st.mean(p[i] for p,_ in P) for i in range(3)],c,*[z for v in d for z in (st.mean(v),e(v))]))
