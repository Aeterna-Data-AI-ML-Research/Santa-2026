import json,re,glob,collections,statistics as st
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
D='/Volumes/pics/kaggle/santa/elfsearch/cpp/'
b=json.load(open(S+'live/bound.json'))
txt=''
for f in glob.glob(S+'r*logs/s*.txt')+glob.glob(S+'live/logs/s[1-4].txt')+[D+'slowmac.log',S+'slowmac_r9a.log']:
    try: txt+=open(f).read().replace('\\n','\n')+'\n'
    except Exception as e: pass
win=set(m.group(1) for m in re.finditer(r'WIN (scored_\d+)',txt))|set(m.group(1) for m in re.finditer(r'run (scored_\d+) \d+ end -\d',txt))|set(re.findall(r'kaggle win (scored_\d+)',txt))
tried=set(re.findall(r'run (scored_\d+)',txt))|win
def cls(v):
    if v[4]<=3: return 'random'
    return 'mixed%d'%(int(v[3]//4*4))
T=collections.defaultdict(lambda:[0,0])
for k in tried:
    v=b[k]; g=v[0]; gb='g>=4' if g>=4 else 'g0..3' if g>=0 else 'g-5..-1' if g>=-5 else 'g<-5'
    T[(cls(v),gb)][1]+=1; T[(cls(v),gb)][0]+=k in win
for k in sorted(T): print(k,'%d/%d'%tuple(T[k]))
print('tried',len(tried),'won',len(win))
# untried by gap
C=collections.defaultdict(list)
for k,v in b.items():
    if k not in tried and v[1]>=100: C[cls(v)].append((v[0],v[1],round(v[3],1),k[-4:]))
for c in sorted(C):
    l=sorted(C[c],reverse=True); print(c,len(l),'gap>=0:',sum(1 for x in l if x[0]>=0),' top:',' '.join('%s:%+d/%d'%(x[3],x[0],x[1]) for x in l[:22]))
json.dump({'tried':sorted(tried),'win':sorted(win)},open(S+'gapsel.json','w'))
