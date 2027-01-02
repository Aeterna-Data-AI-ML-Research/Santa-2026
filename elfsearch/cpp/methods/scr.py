"""scr.py : how close do independent runs (from scratch, or hot restarts that replace most helpers) come to the record, puzzle by puzzle; spread between runs of one puzzle; chance per run of ending below the record"""
import re,glob,json,collections,statistics as st,math
S='/Volumes/pics/kaggle/santa/work/'; T=collections.defaultdict(list)
for q in '34':
    t=open(S+'r46logs/s%s.txt'%q,errors='replace').read(); seen=set()
    for m in re.finditer(r'\brun (scored_\d+) (\d+) slow [^\n"]*?min (\d+) ev (\d+) wall (\d+)',t):
        if m[1] in seen: continue
        seen.add(m[1]); T[m[1]].append((int(m[3])-int(m[2]),'kag'+q))
for l in open(S+'farm/farm.log',errors='replace'):
    m=re.search(r' run (scored_\d+) (\d+) end ([+-]\d+) \[([^\]]*)\]',l)
    if m and re.search('bench=ms[78] ',m[4]): T[m[1]].append((int(m[3]),re.search(r'arm=(\w+)',m[4])[1]))
for k,v in sorted(T.items(),key=lambda x:st.mean(a for a,_ in x[1])): print(k,' '.join('%+d(%s)'%x for x in v))
K=[[a for a,s in v if s[:3]=='kag'] for v in T.values()]; K=[v for v in K if len(v)==2]
w=math.sqrt(sum((a-b)**2 for a,b in K)/2/len(K)); m=[(a+b)/2 for a,b in K]; B=max(0,st.variance(m)-w*w/2); print('pairs',len(K),'spread within a puzzle %.2f, between puzzles %.2f, mean %.2f'%(w,B**.5,st.mean(m)))
pr=lambda x:.5*math.erfc((x+.5)/w/2**.5)      # chance of an end at -1 or lower for a puzzle mean x
mu=st.mean(m); s=sorted(mu+(x-mu)*B/(B+w*w/2) for x in m); print('shrunk puzzle means',[round(x,1) for x in s]); print('chance below the record per run: all %.3f, best half %.3f, best quarter %.3f'%tuple(st.mean(pr(x) for x in s[:n]) for n in (len(s),len(s)//2,len(s)//4)))
