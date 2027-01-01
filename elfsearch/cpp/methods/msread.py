"""msread.py BENCH CTL [SECS] : paired table of the home-machine method tests from farm.log (ends above the record; pairs in order of appearance per puzzle)"""
import re,sys,collections,statistics as st
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; be,c=sys.argv[1:3]; T=collections.defaultdict(list)
for l in open(S+'farm/farm.log'):
    if ' run scored_' not in l or 'bench=%s '%be not in l: continue
    a=l.split(); w=int(a[a.index('wall')+1])
    if len(sys.argv)>3 and not .8*int(sys.argv[3])<w<1.5*int(sys.argv[3]): continue
    T[a[2],re.search(r'arm=(\w+)',l)[1]].append(int(a[5]))
arms=sorted({x for _,x in T}); ids=sorted({x for x,_ in T})
for a in arms:
    x=[st.mean(T[i,a])-st.mean(T[i,c]) for i in ids if T.get((i,a)) and T.get((i,c))]; y=[v for i in ids for v in T.get((i,a),[])]
    print('%-6s runs %3d mean %+.2f | puzzles paired %d diff %+.2f +- %.2f better %d worse %d'%(a,len(y),st.mean(y),len(x),st.mean(x) if x else 0,st.stdev(x)/len(x)**.5 if len(x)>1 else 0,sum(v<0 for v in x),sum(v>0 for v in x)))
