"""staged.py : staged solve. Stage 1 solves only the small targets (up to CUT bits) from scratch; stage 2 gets every stage-1 value as a free start
value and solves the large targets on top of them. Whole program = stage-1 set + stage-2 set.

Why (29 Dec): the five strong public programs of mixed 40-46 bit puzzles are 5-11 steps shorter than our old records and differ in one way: 36-44 values
of up to 20 bits against our 50-61, with the large targets built from earlier targets and large intermediates. A joint anneal builds a wide library of
small values first and never gives it up; solving the small targets alone gives a tight base, and the large targets then have to reuse it.

  python3 staged.py cut ID            -> the cut (bits) at the widest gap in target sizes
  python3 staged.py run ID CUT SEED SECS1 SECS2   -> runs both stages here and prints the total against the record
Farm: queue options st1=CUT (stage 1; its end set goes to farm/st1.jsonl and queues stage 2) and st2=CUT."""
import sys,json,subprocess,os
from run_vsa import rd,P,HERE
from lns import derive
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
ENV={'VSA_NM':'600','VSA_STAGE':'1','VSA_UP':'.6','VSA_PW':'2','VSA_RL':'0','VSA_TR':'1'}
def width(n): return 3 if n<=192 else 4 if n<=256 else 5 if n<=320 else 6 if n<=384 else 7
def cut_of(p,lo=5):
    """bits at the widest gap between sorted target sizes with at least lo targets on each side; None if the targets have no such gap of 3+ bits"""
    b=sorted(t.bit_length() for t in set(p.targets)-set(p.starts)); best=None
    for i in range(lo,len(b)-lo+1):
        g=b[i]-b[i-1]
        if g>=3 and (best is None or g>best[0]): best=(g,b[i-1])
    return best[1] if best else None
def split(p,cut):
    T=[t for t in dict.fromkeys(p.targets) if t not in set(p.starts)]
    return sorted(t for t in T if t.bit_length()<=cut),sorted(t for t in T if t.bit_length()>cut)
def line1(k,cut,B):
    """stage 1: the small targets alone; start set = what the record uses for them (it melts at s 5 anyway). returns line, size of that part of the record"""
    p=P[k]; order,par=derive(p,B[k]); T1,T2=split(p,cut); anc=set(); st=[t for t in T1 if t in par]
    while st:
        z=st.pop()
        if z in anc: continue
        anc.add(z); st+=[u for u in par[z] if u in par]
    c1=[z for z in order if z in anc]
    return ' '.join(map(str,[k,p.limit,len(p.starts),*p.starts,len(T1),*T1,len(c1),*c1])),len(c1),len(T1),len(T2)
def line2(k,cut,V1,B):
    """stage 2: starts = the puzzle's starts + every stage-1 value; targets = the large ones; start set = the rest of the record.
    returns line, the size the new part must beat for a shorter whole program, kept values"""
    p=P[k]; order,par=derive(p,B[k]); T1,T2=split(p,cut); s0=set(p.starts); V1=[v for v in dict.fromkeys(V1) if v not in s0]; s1=set(V1)
    st=list(p.starts)+V1; tg=[t for t in T2 if t not in s1]; rest=[z for z in order if z not in s1]
    return ' '.join(map(str,[k,p.limit,len(st),*st,len(tg),*tg,len(rest),*rest])),len(order)-len(V1),V1,len(rest)
def eng(line,secs,seed,best,n,hi=5.0):
    o=subprocess.run(['nice','-n','15',HERE+'/vslow%d'%width(n),str(secs),str(seed),str(hi),'0.25','.8',str(best),'10','0'],input=line+'\n',capture_output=True,text=True,env={**os.environ,**ENV}).stdout
    s=[l.split() for l in o.splitlines() if l[:2]=='S ']
    return (int(s[-1][2]),list(map(int,s[-1][3:]))) if s else (None,None)
if __name__=='__main__':
    B=rd(S+'live/best.csv'); k='scored_'+sys.argv[2][-4:]; p=P[k]
    if sys.argv[1]=='cut': print(k,'cut',cut_of(p),'sizes',sorted(t.bit_length() for t in p.targets)); sys.exit()
    cut,seed,s1,s2=int(sys.argv[3]),int(sys.argv[4]),float(sys.argv[5]),float(sys.argv[6])
    l1,c1,n1,n2=line1(k,cut,B); print(k,'record',len(B[k]),'cut',cut,'small targets',n1,'large',n2,'| the record spends',c1,'values on the small ones',flush=True)
    m1,V1=eng(l1,s1,seed,999,c1+len(p.starts)+60); print('stage 1 end',m1,flush=True)
    l2,b2,V1,nr=line2(k,cut,V1,B); m2,V2=eng(l2,s2,seed,999,nr+len(V1)+len(p.starts)+60)
    print('stage 2 end',m2,'| whole program',len(V1)+m2,'against the record',len(B[k]),'(%+d)'%(len(V1)+m2-len(B[k])),flush=True)
    if len(V1)+m2<len(B[k]): open(HERE+'/staged_sets.txt','a').write('V %s %d %s\n'%(k,len(V1)+m2,' '.join(map(str,V1+V2))))
