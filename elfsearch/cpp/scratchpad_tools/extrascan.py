"""extrascan.py [--go] : programs hidden in work logs and pools that our pickers never read: gh_pgkm/extra (json / jsonl logs, .prog listings, .ck value sets of the PGKM16
repository) and sefacicek46's excess0 pool. Parsed as data only; every program refereed, every value set checked for closure. Reports programs SHORTER than ours (written to
extra_valid.csv) and equal-length / +1 starts of another lineage that were never queued (value share under 60 %, 120+ steps, classes eq39 mix30 mix40 mix50).
--go: equal-length ones go to the bench (batch ex1, arm x0, 4 runs each)."""
import sys,json,glob,os,re,csv,collections,hashlib
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P,is_valid,feed
csv.field_size_limit(10**9); S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; B=rd(S+'live/best.csv'); R=json.load(open(S+'resid.json'))
def cls(k):
    p=P[k]; b=[t.bit_length() for t in p.targets]; m=sum(b)/len(b)
    if R[k][1]: return 'eq%d'%(10*round((m+1)/10)-1) if m>30 else 'tiny'
    return 'mix%d'%(10*int(m//10))
def split(t): t=t.split(); ns=int(t[2]); nt=int(t[3+ns]); return ' '.join(t[:5+ns+nt][:4+ns+nt]),set(map(int,t[5+ns+nt:5+ns+nt+int(t[4+ns+nt])])),set(map(int,t[3:3+ns]))
rec={}
def vr(k):
    if k not in rec: rec[k]=split(feed(P[k],B[k]))
    return rec[k]
cand=collections.defaultdict(dict); cnt=collections.Counter()
def pid(s):
    m=re.search(r'(?:scored_)?(\d{4})(?!\d)',str(s)); k='scored_'+m[1] if m else None; return k if k in B else None
isprog=lambda x:isinstance(x,list) and x and isinstance(x[0],list) and len(x[0])==4 and x[0][0] in ('+','-','*','/')
def walk(o,k,src):
    if isprog(o):
        cnt['programs']+=1
        if k and len(o)<=len(B[k])+1: cand[k].setdefault(json.dumps(o,separators=(',',':')),src)
        return
    if isinstance(o,dict):
        kk=next((pid(o[x]) for x in ('k','id','pid','puzzle','key') if x in o and pid(o[x])),k)
        for a,b in o.items(): walk(b,pid(a) if re.fullmatch(r'(scored_)?\d{4}',str(a)) and pid(a) else kk,src)
    elif isinstance(o,list):
        for b in o:
            if isinstance(b,(dict,list)): walk(b,k,src)
            elif isinstance(b,str) and b[:2]=='[[' and k:
                try: walk(json.loads(b),k,src)
                except Exception: pass
fs=[f for f in glob.glob(S+'gh_pgkm/extra/*')+glob.glob(S+'poll/ds_sefacicek46__santa-2026-verified-excess0-lineages-pool/**/*',recursive=True) if os.path.isfile(f) and '/._' not in f]
sets=[]
for f in fs:
    n=os.path.basename(f); src=('gh:' if 'gh_pgkm' in f else 'x0:')+n[:60]
    try:
        if f.endswith('.json'): walk(json.load(open(f)),pid(n.split('scored_')[-1]) if 'scored_' in n else None,src)
        elif f.endswith('.jsonl'):
            for l in open(f):
                try: walk(json.loads(l),None,src)
                except ValueError: pass
        elif f.endswith('.csv'):
            for r in csv.reader(open(f,encoding='utf-8-sig',errors='replace')):
                k=next((pid(c) for c in r if re.fullmatch(r'scored_\d{4}',c)),None)
                for c in r:
                    if c[:2]=='[[' and k:
                        try: walk(json.loads(c),k,src)
                        except ValueError: pass
        elif f.endswith('.prog'):
            L=[l.split() for l in open(f)]; p=[[a[0]]+list(map(int,a[1:4])) for a in L if len(a)==4 and a[0] in '+-*/']; walk(p,pid(n.split('scored_')[1]),src)
        elif f.endswith('.ck'):
            k=pid(n.split('scored_')[1]); st=vr(k)[2]
            for l in open(f):
                a=l.split()
                if len(a)>60 and all(x.isdigit() for x in a): sets.append((k,int(a[0]),list(map(int,a[2:] if a[1]==str(len(st)) else a[1:])),src))
    except Exception as e: cnt['unreadable']+=1; print('unreadable',n[:50],repr(e)[:80])
def closed(vals,st,L):       # every value derivable from the starts inside the set
    have=set(st); left=set(vals)-have; go=True
    while left and go:
        go=False; h=sorted(have)
        for w in list(left):
            if any((w-a) in have or (w+a) in have or (w%a==0 and w//a in have) or (w*a<=L and w*a in have) for a in h): have.add(w); left.discard(w); go=True
    return not left
short={}; starts=[]
for k,d in cand.items():
    for t,src in d.items():
        p=json.loads(t)
        try: ok=is_valid(P[k],p)
        except Exception: ok=False
        if not ok: cnt['not valid']+=1; continue
        cnt['valid near']+=1
        if len(p)<len(B[k]) and (k not in short or len(p)<len(short[k][0])): short[k]=(p,src)
        if len(p)>=len(B[k]): starts.append((k,len(p)-len(B[k]),feed(P[k],p).strip(),src))
for k,n,v,src in sets:
    hd,vals,st=vr(k); v=set(v)-st; tg=set(P[k].targets)-st
    if len(v)<=len(B[k])+1 and tg<=v and closed(v,st,P[k].value_limit if hasattr(P[k],'value_limit') else 1<<62):
        cnt['closed sets near']+=1; starts.append((k,len(v)-len(B[k]),hd+' %d '%len(v)+' '.join(map(str,sorted(v))),src))
print(dict(cnt),'value sets read',len(sets),'files',len(fs))
print('SHORTER than ours:',{k:(len(B[k]),len(p),s) for k,(p,s) in short.items()})
print('sets shorter than ours (need a register check):',[(k,d) for k,d,_,_ in starts if d<0])
with open(S+'extra_valid.csv','w',newline='') as h:
    w=csv.writer(h); w.writerow(['id','program']); [w.writerow([k,json.dumps(p,separators=(',',':'))]) for k,(p,_) in short.items()]
have={' '.join(sorted(open(x).read().split())) for x in glob.glob(S+'farm/feeds/*.txt') if '/._' not in x}
pick=collections.defaultdict(list)
for k,d,ft,src in starts:
    if d not in (0,1) or len(B[k])<120 or cls(k) not in ('eq39','mix30','mix40','mix50'): continue
    v=split(ft)[1]; r=vr(k)[1]; sh=len(v&r)/max(1,len(r))
    if sh<.6 and ' '.join(sorted(ft.split())) not in have: pick[(k,d)].append((sh,ft,src))
for d in (0,1):
    ks=sorted(k for k,e in pick if e==d); print('new other-lineage starts at +%d: %d puzzles'%(d,len(ks)))
    for k in ks: x=sorted(pick[(k,d)]); print('  ',k[-4:],cls(k),len(B[k]),'%d candidates, least shared %.0f %%'%(len(x),100*x[0][0]),x[0][2][:60])
if '--go' in sys.argv:
    lines=[]
    for (k,d),x in sorted(pick.items()):
        if d: continue
        got=[]
        for sh,ft,src in sorted(x):
            v=split(ft)[1]
            if all(len(v&g)/len(v)<.8 for g in got) and len(got)<3:
                got.append(v); nm='ex1_%s_%s'%(k[-4:],hashlib.md5(ft.encode()).hexdigest()[:6]); open(S+'farm/feeds/'+nm+'.txt','w').write(ft+'\n')
                lines+=['%s 2200 a40=99 a60=99 hi=0.68 lo=0.25 up=.0375 bench=ex1 arm=x0 feed=%s b=%d eng=el1'%(k[-4:],nm,len(B[k]))]*4
    p=S+'farm/queue.txt'; q=[l for l in open(p).read().split('\n') if l.strip()]; assert not any('bench=ex1' in l for l in q)
    open(p+'.tmp','w').write('\n'.join(lines+q)+'\n'); os.replace(p+'.tmp',p); print('queued',len(lines),'lines; queue',len(q)+len(lines))
