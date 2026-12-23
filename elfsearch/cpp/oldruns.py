import re,json,sys,collections,statistics as st
T=sys.argv[1]; X={}
rx=re.compile(r'run (scored_\d+) (\d+) (rough|best|near) (\S+) up (\S+) (\S+) (\S+) start (\d+) unit (\d+) lengths (\[[\d, ]*\]) min (\d+) wall (\d+)')
for l in open(T,errors='replace'):
    if 'run scored_' not in l: continue
    ts=re.search(r'"timestamp":"([^"]+)"',l); ts=ts[1] if ts else ''
    for m in rx.finditer(l):
        key=m.group(0)
        if key not in X or ts<X[key][0]: X[key]=(ts,m)
R=[(ts,m[1],int(m[2]),m[3],f'{m[5]}/{m[6]}/{m[7]}',int(m[8]),int(m[11]),int(m[12])) for ts,m in X.values()]; R.sort()
print(len(R),'run lines, from',R[0][0] if R else '','to',R[-1][0] if R else ''); json.dump(R,open('oldruns.json','w'))
old=[r for r in R if r[0]<'2026-12-23T04:21']; print('last night:',len(old),'hours %.1f'%(sum(r[7] for r in old)/3600))
def show(Q,name,key):
    G=collections.defaultdict(list); [G[key(r)].append(r) for r in Q]; print(name)
    for g in sorted(G,key=str): x=G[g]; print('  %-9s runs %3d h %5.1f | shortened own start %3.0f%% | reached record %3.0f%% | gains %d'%(g,len(x),sum(r[7] for r in x)/3600,100*st.mean(r[6]<r[5] for r in x),100*st.mean(r[6]<=r[2] for r in x),sum(r[6]<r[2] for r in x)))
if old: show(old,'start above record',lambda r:'%02d'%min(r[5]-r[2],9)); show(old,'0-1 or more',lambda r:'0-1' if r[5]-r[2]<=1 else '2+'); show(old,'record length',lambda r:'%03d'%(r[2]//25*25))
