"""pubcheck.py : referee every public program (all tables under poll/, read as data only) that is SHORTER than our live program of that puzzle. Prints the valid ones
by source and writes them to pubcheck_valid.csv (id,program) for the normal merge."""
import csv,glob,os,sys,json,collections
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P,is_valid
csv.field_size_limit(10**9); S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; B=rd(S+'live/best.csv'); cand=collections.defaultdict(dict)
for f in glob.glob(S+'poll/**/*.csv',recursive=True):
    if '/._' in f or os.path.getsize(f)<50000: continue
    try:
        for r in csv.reader(open(f,encoding='utf-8-sig',errors='replace')):
            if len(r)<2 or r[0] not in B: continue
            t=next((c for c in r[1:] if c[:2]=='[['),None)
            if t and 0<t.count('[')-1<len(B[r[0]]) and t not in cand[r[0]]: cand[r[0]][t]=f
    except Exception: pass
print('puzzles with a shorter-looking public program:',len(cand),'| candidate texts',sum(len(v) for v in cand.values()))
ok={}; bad=collections.Counter(); src=collections.Counter()
for k,v in cand.items():
    for t,f in sorted(v.items(),key=lambda x:x[0].count('[')):
        try: p=json.loads(t); good=is_valid(P[k],p)
        except Exception: good=False
        name=os.path.relpath(f,S+'poll').split('/')[0]
        if good and len(p)<len(B[k]):
            if k not in ok or len(p)<len(ok[k][0]): ok[k]=(p,name)
        else: bad[name]+=1
print('VALID and shorter than ours: %d puzzles, %d steps'%(len(ok),sum(len(B[k])-len(p) for k,(p,_) in ok.items())))
for k,(p,name) in sorted(ok.items()): print('  ',k,len(B[k]),'->',len(p),name[:70]); src[name]+=1
print('not valid, by source:',bad.most_common(6))
with open(S+'pubcheck_valid.csv','w',newline='') as h:
    w=csv.writer(h); w.writerow(['id','program'])
    for k,(p,_) in sorted(ok.items()): w.writerow([k,json.dumps(p,separators=(',',':'))])
