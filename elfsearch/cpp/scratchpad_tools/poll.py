"""Download public sources updated since last poll (state in live/seen.json); 4 at a time."""
import subprocess,glob,os,json,re,time
from concurrent.futures import ThreadPoolExecutor
K=glob.glob(os.path.expanduser('~/Library/Python/*/bin/kaggle'))[0]
sh=lambda a,t=80:subprocess.run([K]+a,capture_output=True,text=True,timeout=t)
seen=json.load(open('live/seen.json')) if os.path.exists('live/seen.json') else {}
items=[]
for p in ('1','2'):
  for q in ('santa 2026','elf calculator'):     # second search term: program datasets without "santa" in the name were missed until 27 Dec
    for l in sh(['datasets','list','-s',q,'--sort-by','updated','-p',p]).stdout.split('\n'):
        m=re.match(r'(\S+/\S+)\s.*?\s(\d+)\s+(20\d\d-\d\d-\d\d \S+)',l)
        if m and int(m[2])<3e7 and ('santa' in l.lower() or 'elf' in l.lower()) and 'length' not in l.lower() and ('ds',m[1],m[3]) not in items: items.append(('ds',m[1],m[3]))
for p in os.environ.get('PAGES','1 2 3 4').split():   # 200 most recently run notebooks (PAGES="1 2 3 4 5 6 7 8" for a backfill)
    for l in sh(['kernels','list','--competition','santa-2026','--sort-by','dateRun','--page-size','50','-p',p]).stdout.split('\n'):
        m=re.match(r'(\S+/\S+)\s.*?(20\d\d-\d\d-\d\d \S+)',l)
        if m: items.append(('k',m[1],m[2]))
new=[i for i in items if seen.get(i[0]+i[1])!=i[2] and i[2]>='2026-12-18']
out='poll'; os.makedirs(out,exist_ok=True)
import threading
LOCK=threading.Lock()
def go(i):
    kind,ref,d=i; q=os.path.join(out,kind+'_'+ref.replace('/','__')); os.makedirs(q,exist_ok=True)
    try: r=sh(['datasets','download',ref,'-p',q,'--unzip','-q','-o'] if kind=='ds' else ['kernels','output',ref,'-p',q,'-o'])
    except subprocess.TimeoutExpired: return
    if r.returncode==0:
        with LOCK:      # saved after every download, so a pass cut off by its time limit keeps what it fetched
            seen[kind+ref]=d; json.dump(seen,open('live/seen.json.tmp','w')); os.replace('live/seen.json.tmp','live/seen.json')
with ThreadPoolExecutor(4) as ex: list(ex.map(go,new))
json.dump(seen,open('live/seen.json','w')); print('items',len(items),'fetched',len(new))
