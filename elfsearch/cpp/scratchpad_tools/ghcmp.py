"""ghcmp.py : compare the program tables downloaded from the public repository PGKM16/2026santakaggle (scratchpad gh_pgkm/files/<branch>/best.csv, data only)
with our live records; every shorter program is checked by our referee (is_valid). Writes gh_pgkm/cand.json = {id: shortest valid shorter program} and gh_pgkm/cand_src.json."""
import sys,csv,json,glob,os,collections
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P,is_valid
csv.field_size_limit(10**9)
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; R=json.load(open(S+'resid.json'))
def cls(k):
    p=P[k]; b=[t.bit_length() for t in p.targets]; m=sum(b)/len(b)
    if R[k][1]: return 'eq%d'%(10*round((m+1)/10)-1) if m>30 else 'tiny'
    return 'mix%d'%(10*int(m//10))
B=rd(S+'live/best.csv'); print('our live total',sum(map(len,B.values())))
best={}; src={}; bad=collections.Counter(); seen={}
for f in sorted(glob.glob(S+'gh_pgkm/files/*/best.csv')):
    br=f.split('/')[-2]
    if os.path.getsize(f)<100000: print(br,'no table'); continue
    X={}
    for r in csv.reader(open(f,encoding='utf-8-sig',errors='replace')):
        if len(r)>=2 and r[0] in B and r[1][:1]=='[':
            try: X[r[0]]=json.loads(r[1])
            except Exception: bad[br]+=1
    sh=[k for k in X if len(X[k])<len(B[k])]
    print('%-34s rows %4d total %6d | shorter than ours: %3d puzzles, %4d steps'%(br,len(X),sum(len(v) for v in X.values()),len(sh),sum(len(B[k])-len(X[k]) for k in sh)))
    for k in sh:
        if k in best and len(best[k])<=len(X[k]): continue
        key=json.dumps(X[k],separators=(',',':'))
        if key not in seen:
            try: seen[key]=bool(is_valid(P[k],X[k]))
            except Exception as e: seen[key]=False
        if seen[key]: best[k]=X[k]; src[k]=br
        else: bad[br+' invalid']+=1
print('unparsed or invalid:',dict(bad))
gain=sum(len(B[k])-len(best[k]) for k in best)
print('VALID shorter programs: %d puzzles, %d steps -> total %d'%(len(best),gain,sum(map(len,B.values()))-gain))
c=collections.Counter(); cs=collections.Counter()
for k in best: c[cls(k)]+=1; cs[cls(k)]+=len(B[k])-len(best[k])
print('by class:',' '.join('%s: %d puzzles %d steps'%(x,c[x],cs[x]) for x in sorted(c)))
print('by branch:',dict(collections.Counter(src.values())))
print('largest:',' '.join('%s %d->%d'%(k[-4:],len(B[k]),len(best[k])) for k in sorted(best,key=lambda k:len(best[k])-len(B[k]))[:25]))
json.dump(best,open(S+'gh_pgkm/cand.json','w')); json.dump(src,open(S+'gh_pgkm/cand_src.json','w'))
