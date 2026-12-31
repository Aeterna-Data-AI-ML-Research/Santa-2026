"""pubfront.py : where does the PUBLIC frontier stand against us? Every downloaded public table under poll/ (read as data only): the total of each complete
submission-like file (1,000 puzzles) with its download time, the total of the best public program per puzzle over all files, and on how many puzzles we lead."""
import csv,glob,os,time,sys,collections
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd
csv.field_size_limit(10**9); S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; B=rd(S+'live/best.csv'); best={}; files=[]
for f in glob.glob(S+'poll/**/*.csv',recursive=True):
    if '/._' in f or os.path.getsize(f)<50000 or 'dw-verify' in f: continue      # that candidate file holds 46 programs that are not valid (pubcheck.py)
    per={}
    try:
        for r in csv.reader(open(f,encoding='utf-8-sig',errors='replace')):
            if len(r)<2 or r[0] not in B: continue
            t=next((c for c in r[1:] if c[:2]=='[['),None)
            if not t: continue
            n=t.count('[')-1
            if n>0 and (r[0] not in per or n<per[r[0]]): per[r[0]]=n
    except Exception as e: continue
    if not per: continue
    for k,n in per.items():
        if k not in best or n<best[k][0]: best[k]=(n,f)
    if len(per)==len(B): files.append((sum(per.values()),os.path.getmtime(f),f.replace(S+'poll/','')))
ours=sum(len(p) for p in B.values()); pub=sum(best.get(k,(len(B[k]),))[0] for k in B)
lead=[(best[k][0]-len(B[k])) for k in B if k in best and best[k][0]>len(B[k])]; behind=[k for k in B if k in best and best[k][0]<len(B[k])]
print('our total %d | best public program per puzzle over all files: %d (we lead by %d steps on %d puzzles; public shorter on %d puzzles)'%(ours,pub,pub-ours,len(lead),len(behind)))
print('complete public files:',len(files),'| best ten single files (total, downloaded, file):')
for tot,mt,f in sorted(files)[:10]: print('  %d  %s  %s'%(tot,time.strftime('%d %b %H:%M',time.localtime(mt)),f[:95]))
print('best single public file by day of download:')
byday=collections.defaultdict(list)
for tot,mt,f in files: byday[time.strftime('%m-%d',time.localtime(mt))].append(tot)
for d in sorted(byday)[-10:]: print('  %s  best %d  files %d'%(d,min(byday[d]),len(byday[d])))
src=collections.Counter(os.path.relpath(best[k][1],S+'poll').split('/')[0] for k in B if k in best and best[k][0]==len(B[k]))
print('puzzles where a public file TIES our length:',sum(src.values()),'| leading sources:',src.most_common(4))
