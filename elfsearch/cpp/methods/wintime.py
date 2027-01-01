"""wintime.py : at what share of a reheat did the first shorter set appear? From the time-stamped Kaggle logs (a PROGRAM / WAT line between start and end of its run)"""
import re,glob,json,collections
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
def lines(f):
    t=open(f,errors='replace').read()
    try: J=json.loads(t)
    except Exception:
        J=[]
        for l in t.split('\n'):
            l=l.strip().lstrip('[,').rstrip(',]')
            try: J.append(json.loads(l))
            except Exception: pass
    return [(d.get('time',0),x) for d in J if isinstance(d,dict) for x in d.get('data','').split('\n') if x]
rows=[]; nr=0; files=0
for f in sorted(glob.glob(S+'r[0-9]*logs/s*.txt'),key=lambda f:int(re.search(r'r(\d+)logs',f)[1])):
    L=lines(f); files+=bool(L); P=collections.defaultdict(list)
    for t,x in L:
        m=re.search(r'PROGRAM[^{]*(\{.*)',x) 
        if m:
            i=re.search(r'scored_\d+',x); n=re.search(r'"(?:n|len|new)": ?(\d+)',x); P[i[0]].append((t,x[:120]))
        m=re.match(r'runf? (scored_\d+) (\d+) slow.*start (\d+) .*hi ([\d.]+) lengths \[(\d+)\] min (\d+).*wall (\d+)',x)
        if m and float(m[4])<=.75 and int(m[7])>900:
            nr+=1; k=m[1]; b=int(m[2]); w=int(m[7]); 
            h=[a for a in P[k] if t-w-5<=a[0]<=t+5]
            if h: rows.append((int(re.search(r'r(\d+)logs',f)[1]),k,b,int(m[6]),round((h[0][0]-(t-w))/w,3),round((h[-1][0]-(t-w))/w,3),w))
print('files',files,'reheats',nr,'with a shorter program',len(rows))
for r in rows: print(r)
import bisect
fr=sorted(r[4] for r in rows); H=collections.Counter(min(9,int(x*10)) for x in fr); print('first hit by tenth of the run',[H[i] for i in range(10)]); 
T=lambda f:.68*(.25/.68)**(f/.9) if f<.9 else .25; print('s at each tenth',[round(T(i/10),2) for i in range(10)])
