"""pfwatch.py END_EPOCH : every 10 minutes, find records that a PUBLIC merge made shorter (not our own wins) and put 4 standard reheats on each at the front of the bench queue (bench=pf1 arm=pub).
Test of 30 Dec: reheats win far more often on records changed in the last day (first 12 runs on public-fresh records: 2 wins)."""
import sys,json,os,time,csv
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; F=S+'farm/'; END=int(sys.argv[1])
def lens():
    from run_vsa import rd
    return {k:len(v) for k,v in rd(S+'live/best.csv').items()}
def own():
    o=set()
    for l in open('/Volumes/pics/kaggle/santa/elfsearch/cpp/wins.jsonl'):
        try: w=json.loads(l); o.add((w['id'],w['new']))
        except Exception: pass
    return o
prev=lens()
while time.time()<END:
    time.sleep(600)
    try: cur=lens()
    except Exception: continue
    o=own(); ch=[k for k in cur if cur[k]<prev.get(k,cur[k]) and (k,cur[k]) not in o]; prev=cur
    if not ch: continue
    new=''.join('%s 2200 a40=99 a60=99 hi=0.68 lo=0.25 up=.0375 bench=pf1 arm=pub eng=el1 rec=1\n'%k[-4:] for r in range(4) for k in ch)
    q=open(F+'queue.txt').read() if os.path.exists(F+'queue.txt') else ''
    open(F+'queue.tmp','w').write(new+q); os.replace(F+'queue.tmp',F+'queue.txt')
    open(S+'night/chain.log','a').write('%s public-fresh records queued for reheats: %s\n'%(time.strftime('%H:%M'),' '.join(k[-4:] for k in ch)))
