"""newmerge.py [HOURS] [--go] : fast public merge. Reads only the public tables downloaded in the last HOURS hours (default 24; poll/ and jan1new/, data only),
referees every program shorter than ours and, with --go, merges the valid ones as PUBLIC gains the way pubhour.sh does (changelog entry, live/pub_pending; the submit
loop publishes). Also lists equal-length programs of another lineage (a value set that differs from ours by 30 % or more): those are good starts for the bench."""
import csv,glob,os,sys,json,collections,time,subprocess
C='/Volumes/pics/kaggle/santa/elfsearch/cpp/'; sys.path.insert(0,C); os.chdir(C)
from run_vsa import rd,P,is_valid
csv.field_size_limit(10**9); S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
H=float(next((a for a in sys.argv[1:] if a[0]!='-'),24)); B=rd(S+'live/best.csv'); short=collections.defaultdict(dict); eq=collections.defaultdict(dict); nf=0
def src(f): return os.path.relpath(f,S).split('/')[1]
for f in glob.glob(S+'poll/**/*.csv',recursive=True)+glob.glob(S+'jan1new/**/*.csv',recursive=True):
    if '/._' in f or os.path.getsize(f)<50000 or os.stat(f).st_ctime<time.time()-H*3600: continue
    nf+=1
    try:
        for r in csv.reader(open(f,encoding='utf-8-sig',errors='replace')):
            if len(r)<2 or r[0] not in B: continue
            t=next((c for c in r[1:] if c[:2]=='[['),None)
            if not t: continue
            n=t.count('[')-1; t=t.replace(' ','')
            if 0<n<len(B[r[0]]): short[r[0]].setdefault(t,f)
            elif n==len(B[r[0]]): eq[r[0]].setdefault(t,f)
    except Exception: pass
ok={}; bad=0
for k,v in short.items():
    for t,f in sorted(v.items(),key=lambda x:x[0].count('[')):
        try: p=json.loads(t); g=is_valid(P[k],p)
        except Exception: g=False
        if g: ok[k]=(p,src(f)); break
        bad+=1
print('files read',nf,'| shorter-looking texts',sum(map(len,short.values())),'| not valid',bad,'| valid shorter puzzles',len(ok),'steps',sum(len(B[k])-len(p) for k,(p,_) in ok.items()))
for k,(p,s) in sorted(ok.items()): print('  ',k,len(B[k]),'->',len(p),s[:70])
json.dump({k:{t:src(f) for t,f in v.items()} for k,v in eq.items()},open(S+'newmerge_eq.json','w'))
if '--go' not in sys.argv or not ok: sys.exit()
for _ in range(30):
    if subprocess.run(['pgrep','-f','gain[.]sh|merge_wins[.]py|bash ./publish[.]sh'],capture_output=True).returncode: break
    time.sleep(5)
else: print('another merge is running, nothing written'); sys.exit(1)
cur=rd(S+'live/best.csv'); new={k:p for k,(p,_) in ok.items() if len(p)<len(cur[k])}
for k,p in new.items(): cur[k]=p
assert len(cur)==1000 and all(is_valid(P[k],cur[k]) for k in P)
n=sum(map(len,cur.values())); c=json.load(open('notebook/changelog.json'))
c['scores'].append([time.strftime('%Y-%m-%d'),n,'merged newer public programs for '+', '.join(sorted(new))])
json.dump(c,open('notebook/changelog.json.tmp','w'),indent=1); os.replace('notebook/changelog.json.tmp','notebook/changelog.json')
with open(S+'live/best.tmp4','w',newline='') as h:
    w=csv.writer(h); w.writerow(['id','program']); [w.writerow([i,json.dumps(cur[i],separators=(',',':'))]) for i in P]
os.replace(S+'live/best.tmp4',S+'live/best.csv'); open(S+'live/pub_pending','w').write(str(time.time()))
print('merged public',{k:len(v) for k,v in new.items()},'total now',n)
