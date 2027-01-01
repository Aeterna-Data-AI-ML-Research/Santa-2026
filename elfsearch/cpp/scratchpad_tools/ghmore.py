"""ghmore.py [--go] [--force] : one check of two more public repositories with Santa programs (user, 1 Jan 16:25: "Yes, add both"): ppx16/santa2026-engines and
codzze/santa-2026-elf-calculator. 1. every branch's file list from the GitHub API (anonymous, generic client name); 2. data files only (csv, json, jsonl, also .gz) whose
content changed are downloaded, pinned to the commit, into gh_more/<owner>__<branch>/; source code and archives are never fetched, nothing is ever run; 3. every program at
or below our live length is refereed; 4. with --go the shorter ones are merged as PUBLIC gains with the repository credited (the submit loop publishes), and equal-length
programs of another lineage (under 60 % shared values, never queued) become starts on the bench (batch gh1). State: gh_more/seen.json. One line to night/chain.log."""
import sys,os,json,csv,gzip,re,glob,subprocess,time,collections,hashlib
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; C='/Volumes/pics/kaggle/santa/elfsearch/cpp/'; G=S+'gh_more/'; GO='--go' in sys.argv
REPOS=('ppx16/santa2026-engines','codzze/santa-2026-elf-calculator'); RUNS=4; csv.field_size_limit(10**9)
def log(*a): print(time.strftime('%d %H:%M'),*a,flush=True)
def note(t):
    log(t)
    if GO: open(S+'night/chain.log','a').write('%s repository check (ppx16, codzze): %s\n'%(time.strftime('%H:%M'),t))
def curl(url,out,secs=120): return subprocess.run(['curl','-s','-m',str(secs),'-A','curl','-o',out,'-w','%{http_code}',url],capture_output=True,text=True).stdout.strip()
def api(path):
    t=G+'api.tmp'; c=curl('https://api.github.com/repos/'+path,t,40)
    try: d=json.load(open(t))
    except Exception: d=None
    if c!='200' or d is None: raise RuntimeError('http '+c)
    return d
os.makedirs(G,exist_ok=True); seen=json.load(open(G+'seen.json')) if os.path.exists(G+'seen.json') else {}; got=[]; fail=[]; sha={}
for repo in REPOS:
    try: br=[(b['name'],b['commit']['sha']) for b in api(repo+'/branches?per_page=100')]
    except Exception as e: fail.append(repo+' '+str(e)); continue
    for n,s in br:
        d=repo.split('/')[0]+'__'+re.sub(r'[^\w.-]','_',n); sha[d]=(repo,s[:7])
        if seen.get(d,{}).get('commit')==s and '--force' not in sys.argv: continue
        try: tree=[x for x in api('%s/git/trees/%s?recursive=1'%(repo,s))['tree'] if x['type']=='blob']
        except Exception as e: fail.append(d+' '+str(e)); continue
        old=seen.get(d,{}).get('files',{}); new={}; bad=0
        for x in tree:
            p=x['path']
            if not re.search(r'\.(csv|json|jsonl)(\.gz)?$',p) or not 500<x.get('size',0)<40_000_000: continue
            f=G+d+'/'+re.sub(r'[^\w.-]','_',p.replace('/','__')); new[p]=x['sha']
            if old.get(p)==x['sha'] and os.path.exists(f): continue
            os.makedirs(G+d,exist_ok=True); c=curl('https://raw.githubusercontent.com/%s/%s/%s'%(repo,s,p.replace(' ','%20')),f+'.tmp')
            if c=='200' and os.path.getsize(f+'.tmp')==x['size']: os.replace(f+'.tmp',f); got.append(f)
            else: bad+=1; fail.append(d+'/'+p+' http '+c); os.path.exists(f+'.tmp') and os.remove(f+'.tmp')
        if not bad: seen[d]={'commit':s,'files':new}
if fail: log('not read:',fail[:6])
json.dump(seen,open(G+'seen.tmp','w')); os.replace(G+'seen.tmp',G+'seen.json')
if not got and '--force' not in sys.argv and not os.path.exists(G+'todo'): note('no new data files'+(', %d downloads failed (tried again next time)'%len(fail) if fail else '')); sys.exit(1 if fail else 0)
open(G+'todo','w').write('unread downloads\n')      # stays until the files were read to the end, so a broken-off check is repeated
sys.path.insert(0,C); os.chdir(C)
from run_vsa import rd,P,is_valid,feed
_b=next((x[7:] for x in sys.argv if x[:7]=='--base='),''); GO=GO and not _b      # --base=FILE: compare with another table, as a test (never merges)
B=rd(_b or S+'live/best.csv'); R=json.load(open(S+'resid.json')); cnt=collections.Counter(); cand=collections.defaultdict(dict)
def cls(k):
    b=[t.bit_length() for t in P[k].targets]; m=sum(b)/len(b)
    if R[k][1]: return 'eq%d'%(10*round((m+1)/10)-1) if m>30 else 'tiny'
    return 'mix%d'%(10*int(m//10))
def pid(x): x=str(x); x=x if x.startswith('scored_') else 'scored_'+x; return x if x in B else None
isprog=lambda x:isinstance(x,list) and x and all(isinstance(r,list) and len(r)==4 and r[0] in ('+','-','*','/') for r in x)
def walk(o,k,src):
    if isprog(o):
        cnt['programs read']+=1
        if k and len(o)<=len(B[k]): cand[k].setdefault(json.dumps(o,separators=(',',':')),src)
    elif isinstance(o,dict):
        kk=next((pid(o[x]) for x in ('k','id','pid','puzzle','key') if isinstance(o.get(x),str) and pid(o[x])),k)
        for a,b in o.items(): walk(b,pid(a) or kk,src)
    elif isinstance(o,list):
        for b in o: isinstance(b,(dict,list)) and walk(b,k,src)
    elif isinstance(o,str) and o[:2]=='[[' and k:
        try: walk(json.loads(o),k,src)
        except ValueError: pass
def text(f):      # at most 400 MB after unpacking
    return (gzip.open(f) if f.endswith('.gz') else open(f,'rb')).read(400_000_000).decode('utf-8-sig','replace')
for f in sorted(glob.glob(G+'*__*/*')):
    if os.path.basename(f)[:2]=='._' or f.endswith('.tmp'): continue
    src=f[len(G):]; b=f[:-3] if f.endswith('.gz') else f
    try:
        if b.endswith('.csv'):
            for r in csv.reader(text(f).splitlines(True)):
                k=next((pid(c) for c in r if c.startswith('scored_') and pid(c)),None)
                for c in r: c[:2]=='[[' and walk(c,k,src)
        elif b.endswith('.jsonl'):
            for l in text(f).split('\n'):
                try: l.strip() and walk(json.loads(l),None,src)
                except ValueError: cnt['bad lines']+=1
        else: walk(json.loads(text(f)),None,src)
    except Exception as e: cnt['unreadable files']+=1; log('unreadable',src,repr(e)[:100])
short={}; eq=collections.defaultdict(list)
vals=lambda t:(lambda a:set(a[5+int(a[2])+int(a[3+int(a[2])]):]))(t.split())
have={' '.join(sorted(open(x).read().split())) for x in glob.glob(S+'farm/feeds/*.txt') if '/._' not in x}
for k,d in cand.items():
    v0=vals(feed(P[k],B[k]))
    for t,src in sorted(d.items(),key=lambda x:x[0].count('[')):
        try: p=json.loads(t); ok=is_valid(P[k],p)
        except Exception: ok=False
        if not ok: cnt['near but not valid']+=1; continue
        cnt['valid at or below our length']+=1
        if len(p)<len(B[k]):
            if k not in short or len(p)<len(short[k][0]): short[k]=(p,src)
        elif len(p)>=120 and cls(k) in ('eq39','mix30','mix40','mix50'):
            ft=feed(P[k],p).strip(); v=vals(ft); sh=len(v&v0)/max(1,len(v0))
            if sh<.6 and ' '.join(sorted(ft.split())) not in have: eq[k].append((sh,ft,v,src))
starts=[]
for k,x in sorted(eq.items()):
    if k in short: continue
    g=[]
    for sh,ft,v,src in sorted(x,key=lambda x:x[0]):
        if len(g)<3 and all(len(v&y)/len(v)<.8 for y in g): g.append(v); starts.append((k,len(B[k]),sh,ft,src))
log('files fetched',len(got),'|',dict(cnt)); log('SHORTER than ours:',{k[-4:]:(len(B[k]),len(p),s) for k,(p,s) in sorted(short.items())})
log('new equal-length starts of another lineage:',len(starts),'on',len({x[0] for x in starts}),'puzzles',[(k[-4:],cls(k),n,'%.0f%%'%(100*sh),s[:24]) for k,n,sh,_,s in starts])
if not GO: sys.exit()
msg='no valid program shorter than ours'
if short:
    for _ in range(60):
        if subprocess.run(['pgrep','-f','gain[.]sh|merge_wins[.]py|bash ./publish[.]sh|pubhour[.]sh|newmerge[.]py'],capture_output=True).returncode: break
        time.sleep(15)
    else: note('%d shorter programs found, but another merge was running; tried again next time'%len(short)); sys.exit(1)
    cur=rd(S+'live/best.csv'); before=sum(map(len,cur.values())); new={k:(p,s) for k,(p,s) in short.items() if len(p)<len(cur[k])}
    for k,(p,s) in new.items(): cur[k]=p
    assert len(cur)==1000 and all(is_valid(P[k],cur[k]) for k in P)
    n=sum(map(len,cur.values()))
    if new:
        cr=sorted({'github.com/%s (commit %s)'%sha.get(s.split('/')[0],(s.split('/')[0],'?')) for _,s in new.values()}); f=C+'notebook/changelog.json'; c=json.load(open(f))
        c['scores'].append([time.strftime('%Y-%m-%d'),n,'merged public programs from %s for %d puzzles, %d instructions: %s'%(', '.join(cr),len(new),before-n,', '.join(sorted(new)))])
        json.dump(c,open(f+'.tmp','w'),indent=1); os.replace(f+'.tmp',f); t=S+'live/best.tmp_gm'
        with open(t,'w',newline='') as h:
            w=csv.writer(h); w.writerow(['id','program']); [w.writerow([i,json.dumps(cur[i],separators=(',',':'))]) for i in P]
        os.replace(t,S+'live/best.csv'); open(S+'live/pub_pending','w').write(str(time.time())); msg='merged public: %d puzzles, %d steps, total %d -> %d'%(len(new),before-n,before,n)
if starts:
    lines=[]
    for k,n,sh,ft,src in sorted(starts,key=lambda x:x[2]):
        nm='gh1_%s_%s'%(k[-4:],hashlib.md5(ft.encode()).hexdigest()[:6]); open(S+'farm/feeds/'+nm+'.txt','w').write(ft+'\n')
        lines.append('%s 2200 a40=99 a60=99 hi=0.68 lo=0.25 up=.0375 bench=gh1 arm=%s feed=%s b=%d eng=el1'%(k[-4:],src.split('__')[0],nm,n))
    p=S+'farm/queue.txt'; q=[l for l in open(p).read().split('\n') if l.strip()]; open(p+'.tmp','w').write('\n'.join(lines*RUNS+q)+'\n'); os.replace(p+'.tmp',p)
    r=subprocess.run([sys.executable,S+'qorder.py','--go'],capture_output=True,text=True,cwd=S); log((r.stdout+r.stderr).strip()[-200:]); msg+='; %d new equal-length starts queued for the bench'%len(starts)
os.remove(G+'todo'); note(msg)
