"""ghpoll.py [--force] : one check of the public repository github.com/PGKM16/2026santakaggle (user, 30 Dec: "add a timer to check every 12 hours if the git repo got
updated and if there are merges we can do with the new updates"; the source itself was approved with "Yes, merge it").
1. branch list from the GitHub API (anonymous, generic client name); 2. data/best.csv of every branch whose commit changed (or is new) is downloaded, pinned to the
commit, into gh_pgkm/files/<branch>/ (data only, never run); 3. if anything changed, ghcmp.py referees every program shorter than our live record;
4. ghmerge.py merges the valid ones as PUBLIC gains (changelog entry with the commits; the submit loop then publishes). State: gh_pgkm/seen.json.
One line per check goes to night/chain.log; details to night/ghwatch.log."""
import sys,os,json,subprocess,time
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; G=S+'gh_pgkm/'; REPO='PGKM16/2026santakaggle'
def log(*a):
    l=time.strftime('%d %H:%M ')+' '.join(map(str,a)); print(l,flush=True)
def note(t): open(S+'night/chain.log','a').write('%s repository check (PGKM16): %s\n'%(time.strftime('%H:%M'),t))
def curl(url,out,secs=120):
    r=subprocess.run(['curl','-s','-m',str(secs),'-A','curl','-o',out,'-w','%{http_code}',url],capture_output=True,text=True); return r.stdout.strip()
br=[]
for page in (1,2,3):
    code=curl('https://api.github.com/repos/%s/branches?per_page=100&page=%d'%(REPO,page),G+'branches.tmp',40)
    try: b=json.load(open(G+'branches.tmp'))
    except Exception: b=None
    if code!='200' or not isinstance(b,list): log('branch list failed, http',code); note('branch list could not be read (http %s); nothing done'%code); sys.exit(1)
    br+=[(x['name'],x['commit']['sha']) for x in b]
    if len(b)<100: break
json.dump([{'name':n,'commit':{'sha':s}} for n,s in br],open(G+'branches.json.tmp','w')); os.replace(G+'branches.json.tmp',G+'branches.json')
seen=json.load(open(G+'seen.json')) if os.path.exists(G+'seen.json') else {}
changed=[(n,s) for n,s in br if seen.get(n)!=s]
if '--force' in sys.argv: changed=br
log('branches',len(br),'changed or new',len(changed))
got=0
for n,s in changed:
    d=G+'files/'+n.replace('/','__'); os.makedirs(d,exist_ok=True); tmp=d+'/best.tmp'
    code=curl('https://raw.githubusercontent.com/%s/%s/data/best.csv'%(REPO,s),tmp)
    size=os.path.getsize(tmp) if os.path.exists(tmp) else 0
    if code=='200' and size>100000: os.replace(tmp,d+'/best.csv'); seen[n]=s; got+=1; log(' fetched',n,s[:7],size)
    elif code=='404': seen[n]=s; log(' no table on',n,s[:7]); os.path.exists(tmp) and os.remove(tmp)
    else: log(' download failed',n,s[:7],'http',code,'size',size); os.path.exists(tmp) and os.remove(tmp)      # not marked seen: tried again at the next check
json.dump(seen,open(G+'seen.json.tmp','w')); os.replace(G+'seen.json.tmp',G+'seen.json')
if not changed: note('no new commits on %d branches'%len(br)); sys.exit()
if not got: note('%d branches changed, no new program table'%len(changed)); sys.exit()
r=subprocess.run([sys.executable,'-I',S+'ghcmp.py'],capture_output=True,text=True,cwd=S); log(r.stdout[-600:].strip()); r.stderr.strip() and log('ghcmp error',r.stderr[-300:])
cand=json.load(open(G+'cand.json')) if r.returncode==0 and os.path.exists(G+'cand.json') else {}
def alts():      # 31 Dec: equal-length programs of another lineage are the best starting points we have (23 % of reheats win); queue the new ones (bench batch eq1, arms n1-n3)
    try:
        q=subprocess.run([sys.executable,'-I',S+'mkeq1.py','--go','--new'],capture_output=True,text=True,cwd=S,timeout=1800); o=([x for x in q.stdout.strip().split('\n') if x] or ['no output'])[-1]; log('equal-length starts:',o); q.stderr.strip() and log('mkeq1 error',q.stderr[-300:])
        if o.startswith('queued') and not o.startswith('queued 0 '): note('new equal-length starts for the bench: '+o)
    except Exception as x: log('mkeq1 failed',x)
if not cand: note('%d branches changed (%d tables fetched); no valid program shorter than ours'%(len(changed),got)); alts(); sys.exit()
for t in range(15):
    m=subprocess.run([sys.executable,'-I',S+'ghmerge.py'],capture_output=True,text=True,cwd=S); out=(m.stdout+m.stderr).strip().split('\n')[-1]; log(out)
    if m.returncode==0: break
    time.sleep(60)
note('%d branches changed; %s'%(len(changed),out))
alts()
