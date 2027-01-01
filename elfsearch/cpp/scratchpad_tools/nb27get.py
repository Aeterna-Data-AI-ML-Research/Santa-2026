"""nb27get.py : list every public competition notebook whose last run is in 2027 and download its source (text only, never run), 6 at a time; kernels listed page by page until 2026"""
import subprocess,glob,os,re,json
from concurrent.futures import ThreadPoolExecutor
K=glob.glob(os.path.expanduser('~/Library/Python/*/bin/kaggle'))[0]; S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/nb27/'
def sh(a,t=70):
    try: return subprocess.run([K]+a,capture_output=True,text=True,timeout=t)
    except subprocess.TimeoutExpired: return None
def page(x):
    so,p=x; r=sh(['kernels','list','--competition','santa-2026','--sort-by',so,'--page-size','100','-p',str(p)]); out=[]
    for l in (r.stdout if r else '').split('\n'):
        m=re.match(r'(\S+/\S+)\s.*?(20\d\d-\d\d-\d\d \S+)',l)
        if m: out.append((m[1],m[2]))
    return out
with ThreadPoolExecutor(6) as ex: L=list(ex.map(page,[(s,p) for s in ('dateRun','dateCreated','hotness') for p in (1,2)]))
al={r:d for l in L for r,d in l}; new={r:d for r,d in al.items() if d>='2027' and not r.startswith('moranzavdi/')}
print('listed',[len(l) for l in L],'| distinct',len(al),'| run in 2027',len(new),'| oldest on dateRun page 2',L[1][-1] if L[1] else None)
def pull(r):
    d=S+'src/'+r.replace('/','__'); os.makedirs(d,exist_ok=True); x=sh(['kernels','pull',r,'-p',d,'-m']); return r,bool(x and x.returncode==0 and [f for f in os.listdir(d) if f[-6:]=='.ipynb' or f[-3:]=='.py'])
with ThreadPoolExecutor(6) as ex: R=list(ex.map(pull,new))
print('sources',sum(o for _,o in R),'failed',[r for r,o in R if not o]); json.dump(new,open(S+'list.json','w'),indent=1)
