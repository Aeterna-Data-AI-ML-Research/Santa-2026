"""ghmerge.py : merge the refereed shorter programs of the public repository PGKM16/2026santakaggle (gh_pgkm/cand.json, made by ghcmp.py) into live/best.csv
as PUBLIC gains: changelog entry first (so gain.sh credits nothing to our engine), then the table, then live/pub_pending. Same steps as the block in pubhour.sh."""
import sys,json,os,csv,subprocess,time,collections
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P,is_valid
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; C='/Volumes/pics/kaggle/santa/elfsearch/cpp/'
busy=subprocess.run(['pgrep','-f','pubhour.sh|merge_wins.py|gain.sh|bash ./publish.sh'],capture_output=True,text=True).stdout.split()
if busy: print('another writer is running',busy,'- try again'); sys.exit(1)
M=json.load(open(S+'gh_pgkm/cand.json')); src=json.load(open(S+'gh_pgkm/cand_src.json'))
cur=rd(S+'live/best.csv'); before=sum(map(len,cur.values()))
new={k:v for k,v in M.items() if len(v)<len(cur[k]) and is_valid(P[k],v)}
if not new: print('nothing shorter'); sys.exit()
old={k:len(cur[k]) for k in new}
for k,v in new.items(): cur[k]=v
n=sum(map(len,cur.values()))
sha={x['name'].replace('/','__'):x['commit']['sha'][:7] for x in json.load(open(S+'gh_pgkm/branches.json'))}   # commit of each branch table, for the credit line
used=sorted({sha.get(src[k],src[k]) for k in new})
f=C+'notebook/changelog.json'; c=json.load(open(f))
c['scores'].append([time.strftime('%Y-%m-%d'),n,'merged public programs from github.com/PGKM16/2026santakaggle (data/best.csv, commits %s) for %d puzzles, %d instructions: %s'%(', '.join(used),len(new),before-n,', '.join(sorted(new)))])
json.dump(c,open(f+'.tmp','w'),indent=1); os.replace(f+'.tmp',f)
t=S+'live/best.tmp_gh'
with open(t,'w',newline='') as h:
    w=csv.writer(h); w.writerow(['id','program']); [w.writerow([i,json.dumps(cur[i],separators=(',',':'))]) for i in P]
os.replace(t,S+'live/best.csv'); open(S+'live/pub_pending','w').write(str(time.time()))
mj=S+'gh_pgkm/merged.json'; allm=json.load(open(mj)) if os.path.exists(mj) else {}; allm.update({k:[old[k],len(new[k]),src[k]] for k in new}); json.dump(allm,open(mj,'w'))   # every record this source ever gave us
print('merged public (PGKM16 repository): %d puzzles, %d steps, total %d -> %d'%(len(new),before-n,before,n))
