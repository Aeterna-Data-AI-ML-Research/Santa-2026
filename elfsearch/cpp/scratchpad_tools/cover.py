"""cover.py : is every recently run public notebook and every matching dataset in our poll? Lists what the poll's two pages miss."""
import subprocess,glob,os,json,re
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
K=glob.glob(os.path.expanduser('~/Library/Python/*/bin/kaggle'))[0]
sh=lambda a:subprocess.run([K]+a,capture_output=True,text=True,timeout=90).stdout
seen=json.load(open(S+'live/seen.json'))
def kern(sort,pages):
    r=[]
    for p in pages:
        for l in sh(['kernels','list','--competition','santa-2026','--sort-by',sort,'--page-size','50','-p',str(p)]).split('\n'):
            m=re.match(r'(\S+/\S+)\s.*?(20\d\d-\d\d-\d\d \S+)',l)
            if m: r.append((m[1],m[2]))
    return r
for sort,pages in (('dateRun',range(1,7)),('scoreDescending',range(1,3)),('voteCount',range(1,3)),('hotness',range(1,3))):
    r=kern(sort,pages); miss=[x for x in r if seen.get('k'+x[0])!=x[1] and x[1]>='2026-12-18' and 'moranzavdi' not in x[0]]
    print(sort,'listed',len(r),'oldest',min((x[1] for x in r),default=''),'| not fetched at this date:',len(miss),miss[:12])
ds=set()
for q in ('santa 2026','elf calculator','santa-2026','elf programs','santa2026'):
    for p in ('1','2','3'):
        for l in sh(['datasets','list','-s',q,'--sort-by','updated','-p',p]).split('\n'):
            m=re.match(r'(\S+/\S+)\s.*?\s(\d+)\s+(20\d\d-\d\d-\d\d \S+)',l)
            if m: ds.add((m[1],m[3],int(m[2])))
miss=[x for x in ds if seen.get('ds'+x[0])!=x[1] and x[1]>='2026-12-18']
print('datasets found',len(ds),'| not fetched at this date:',len(miss),sorted(miss,key=lambda x:x[1])[-15:])
