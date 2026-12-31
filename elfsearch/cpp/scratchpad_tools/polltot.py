"""polltot.py : total length of every program table fetched today in poll/ (no validity check), and how many puzzles are shorter than our records."""
import csv,json,glob,os,time,sys
csv.field_size_limit(10**9)
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
B={r[0]:len(json.loads(r[1])) for r in list(csv.reader(open(S+'live/best.csv')))[1:]}
out=[]
for f in glob.glob(S+'poll/**/*.csv',recursive=True):
    if os.path.getmtime(f)<time.time()-3600*float(sys.argv[1] if len(sys.argv)>1 else 10) or os.path.getsize(f)<200000: continue
    try:
        L={}
        for r in csv.reader(open(f,encoding='utf-8-sig',errors='replace')):
            if len(r)>=2 and r[0] in B and r[1][:1]=='[':
                try: n=len(json.loads(r[1]))
                except Exception: continue
                L[r[0]]=min(n,L.get(r[0],10**9))
        if len(L)>=900:
            sh=[k for k in L if L[k]<B[k]]
            out.append((sum(L.values())+sum(B[k] for k in B if k not in L),len(L),len(sh),sum(B[k]-L[k] for k in sh),time.strftime('%H:%M',time.localtime(os.path.getmtime(f))),f.replace(S+'poll/','')[:95]))
    except Exception as e: pass
for x in sorted(out)[:25]: print('%d rows %d shorter-than-ours %d (%d steps) fetched %s %s'%x)
print('tables read:',len(out))
