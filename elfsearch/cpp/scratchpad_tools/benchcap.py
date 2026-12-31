"""benchcap.py [HOURS] : bench capacity by machine over the last HOURS (default 6): runs, runs flagged WEAK, CPU-hours of full-speed work, wins; and by hour for the second Mac."""
import re,sys,collections,time
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; H=float(sys.argv[1]) if len(sys.argv)>1 else 6
now=time.localtime(); nowm=now.tm_hour*60+now.tm_min; L=[l for l in open(S+'farm/farm.log',errors='replace') if re.match(r'\d\d:\d\d (run|weak) ',l)]
# keep the last block of lines whose clock time lies within H hours before now (the log has no date: walk back until the time jumps forward)
keep=[]; prev=nowm
for l in reversed(L):
    m=int(l[:2])*60+int(l[3:5])
    if m>prev+5: break
    if nowm-m>H*60: break
    prev=m; keep.append(l)
c=collections.defaultdict(collections.Counter); hr=collections.defaultdict(collections.Counter)
for l in keep:
    if ' run ' not in l[:10]: continue
    w=re.search(r'@(\S+)',l); wall=re.search(r' wall (\d+)',l)
    if not w: continue
    n=w.group(1); c[n]['runs']+=1; weak=' WEAK' in l; c[n]['weak']+=weak; c[n]['good_s']+=0 if weak else int(wall.group(1)) if wall else 0; c[n]['wins']+=bool(re.search(r' end -\d',l))
    if n.startswith('mac-') and n!='mac-local': hr[l[:2]]['runs']+=1; hr[l[:2]]['weak']+=weak
print('last %.0f hours:'%H)
for n,v in sorted(c.items()): print('  %-26s runs %3d  flagged slow %3d  full-speed CPU-hours %.1f (%.1f per hour)  shorter %d'%(n,v['runs'],v['weak'],v['good_s']/3600,v['good_s']/3600/H,v['wins']))
print('second Mac by hour (runs / flagged slow):',' '.join('%s:%d/%d'%(h,v['runs'],v['weak']) for h,v in sorted(hr.items())))
