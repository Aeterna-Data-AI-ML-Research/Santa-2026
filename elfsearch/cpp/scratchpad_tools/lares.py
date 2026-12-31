"""lares.py DIR ARMSFILE : paired read of a lookahead round. Notebooks 1,3 ran with VSA_LA=1, notebooks 2,4 without, on the same puzzles (1 with 2, 3 with 4)."""
import re,sys,json,collections,statistics as st
D=sys.argv[1]; R={}
for q in (1,2,3,4):
    runs=collections.defaultdict(list); la=[0,0,0,0]; prog=0
    try: t=open(f'{D}/s{q}.txt').read()
    except OSError: t=''
    for m in re.finditer(r'run (scored_\d+) (\d+) slow.*?lengths \[(\d+)\]',t): runs[m.group(1)].append(int(m.group(3))-int(m.group(2)))
    for m in re.finditer(r'LA plans judged (\d+), with extra droppable (\d+), taken for it (\d+), extra values (\d+)',t):
        for i in range(4): la[i]+=int(m.group(i+1))
    for nm in ('DP deep','DW weighted','DQ product'):
        dp=[0,0,0,0]
        for m in re.finditer(nm+r' scans (\d+), plans found (\d+), accepted (\d+), values saved by them (\d+)',t):
            for i in range(4): dp[i]+=int(m.group(i+1))
        if dp[0]: print('notebook %d %s scan: %d scans, %d plans found, %d accepted, %d values saved'%(q,nm[3:],*dp))
    prog=len(re.findall(r'PROGRAM',t)); R[q]=(runs,la,prog)
    d=[x for v in runs.values() for x in v]
    print('notebook %d (%s): %d runs, mean end against record %+.2f, shorter %d, level %d, PROGRAM lines %d'%(q,'test arm' if q in (1,3) else 'control',len(d),st.mean(d) if d else 0,sum(1 for x in d if x<0),sum(1 for x in d if x==0),prog)+(' | plans judged %d, with a side gain %d, taken %d'%tuple(la[:3]) if la[0] else ''))
for a,b in ((1,2),(3,4)):
    ra,rb=R[a][0],R[b][0]; ks=[k for k in ra if k in rb]; d=[st.mean(ra[k])-st.mean(rb[k]) for k in ks]
    if len(d)>1: print('pair %d-%d: %d puzzles in both, test arm minus control: mean %+.2f, standard error %.2f, better on %d, worse on %d'%(a,b,len(d),st.mean(d),st.stdev(d)/len(d)**.5,sum(1 for x in d if x<0),sum(1 for x in d if x>0)))
