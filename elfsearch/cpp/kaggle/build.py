"""Bundle my engine into one self-contained Kaggle script (kaggle/run.py). Nothing is uploaded by this file."""
import base64,zlib,os
H=os.path.dirname(os.path.abspath(__file__)); b=lambda f:base64.b85encode(zlib.compress(open(f,'rb').read(),9)).decode()
E=os.path.join(H,'..'); X=os.path.join(E,'..','elfsearch')
files={'vsa.cpp':b(E+'/vsa.cpp'),**{f'elfsearch/{m}.py':b(f'{X}/{m}.py') for m in ('__init__','core','valueset','schedule')}}
import json as _j
wins=[_j.loads(l) for l in open(E+'/wins.jsonl')]
src='FILES='+repr(files)+'\nWINS='+repr([(w['id'],w['p']) for w in wins])+'''
import base64,zlib,os,subprocess,sys,json,csv,glob,random,time
from concurrent.futures import ThreadPoolExecutor
os.makedirs('elfsearch',exist_ok=True)
for f,d in FILES.items(): open(f,'wb').write(zlib.decompress(base64.b85decode(d)))
for w in (3,4,5,6): subprocess.run(['g++','-O3','-march=native','-std=c++20','-w',f'-DWW={w}','vsa.cpp','-o',f'vsa{w}'],check=True)
sys.path.insert(0,'.')
from elfsearch.core import load_puzzles,replay,is_valid
from elfsearch.valueset import ValueSet
from elfsearch.schedule import to_program
csv.field_size_limit(10**9); HOURS=float(os.environ.get('HOURS','3')); END=time.time()+3600*HOURS
ROOT=os.environ.get('INPUT','/kaggle/input'); P=load_puzzles(glob.glob(ROOT+'/**/puzzles.csv',recursive=True)[0]); best={}
for f in glob.glob(ROOT+'/**/*.csv',recursive=True):
    try: rows=list(csv.reader(open(f)))
    except Exception: continue
    if not rows or rows[0]!=['id','program']: continue
    for k,s in rows[1:]:
        try: p=json.loads(s)
        except Exception: continue
        if k in P and (k not in best or len(p)<len(best[k])) and is_valid(P[k],p): best[k]=p
for k,p in WINS:
    if k in best and len(p)<len(best[k]) and is_valid(P[k],p): best[k]=p
print('cpus',os.cpu_count(),'start',len(best),sum(map(len,best.values())),flush=True)
GAP=set(['scored_0001', 'scored_0002', 'scored_0003', 'scored_0016', 'scored_0031', 'scored_0033', 'scored_0035', 'scored_0036', 'scored_0037', 'scored_0038', 'scored_0047', 'scored_0049', 'scored_0051', 'scored_0058', 'scored_0060', 'scored_0067', 'scored_0074', 'scored_0079', 'scored_0087', 'scored_0090', 'scored_0094', 'scored_0104', 'scored_0105', 'scored_0106', 'scored_0107', 'scored_0110', 'scored_0111', 'scored_0117', 'scored_0119', 'scored_0146', 'scored_0148', 'scored_0159', 'scored_0163', 'scored_0165', 'scored_0166', 'scored_0167', 'scored_0168', 'scored_0170', 'scored_0172', 'scored_0174', 'scored_0176', 'scored_0183', 'scored_0193', 'scored_0203', 'scored_0204', 'scored_0207', 'scored_0217', 'scored_0218', 'scored_0230', 'scored_0242', 'scored_0249', 'scored_0251', 'scored_0255', 'scored_0257', 'scored_0258', 'scored_0265', 'scored_0268', 'scored_0269', 'scored_0273', 'scored_0275', 'scored_0279', 'scored_0285', 'scored_0287', 'scored_0292', 'scored_0299', 'scored_0314', 'scored_0319', 'scored_0321', 'scored_0324', 'scored_0328', 'scored_0333', 'scored_0334', 'scored_0335', 'scored_0336', 'scored_0349', 'scored_0357', 'scored_0363', 'scored_0373', 'scored_0374', 'scored_0375', 'scored_0380', 'scored_0398', 'scored_0400', 'scored_0403', 'scored_0411', 'scored_0424', 'scored_0426', 'scored_0438', 'scored_0440', 'scored_0441', 'scored_0442', 'scored_0444', 'scored_0446', 'scored_0447', 'scored_0448', 'scored_0458', 'scored_0468', 'scored_0470', 'scored_0482', 'scored_0493', 'scored_0494', 'scored_0497', 'scored_0508', 'scored_0526', 'scored_0527', 'scored_0528', 'scored_0536', 'scored_0541', 'scored_0546', 'scored_0552', 'scored_0571', 'scored_0576', 'scored_0580', 'scored_0581', 'scored_0582', 'scored_0594', 'scored_0606', 'scored_0609', 'scored_0612', 'scored_0622', 'scored_0628', 'scored_0629', 'scored_0638', 'scored_0644', 'scored_0647', 'scored_0655', 'scored_0662', 'scored_0671', 'scored_0672', 'scored_0680', 'scored_0682', 'scored_0687', 'scored_0698', 'scored_0702', 'scored_0706', 'scored_0712', 'scored_0725', 'scored_0728', 'scored_0729', 'scored_0742', 'scored_0744', 'scored_0748', 'scored_0751', 'scored_0756', 'scored_0757', 'scored_0762', 'scored_0766', 'scored_0774', 'scored_0781', 'scored_0788', 'scored_0790', 'scored_0793', 'scored_0797', 'scored_0799', 'scored_0808', 'scored_0813', 'scored_0815', 'scored_0819', 'scored_0820', 'scored_0821', 'scored_0826', 'scored_0827', 'scored_0834', 'scored_0840', 'scored_0845', 'scored_0848', 'scored_0857', 'scored_0859', 'scored_0865', 'scored_0870', 'scored_0875', 'scored_0876', 'scored_0905', 'scored_0906', 'scored_0915', 'scored_0936', 'scored_0939', 'scored_0944', 'scored_0952', 'scored_0964', 'scored_0965', 'scored_0970', 'scored_0974', 'scored_0979', 'scored_0991', 'scored_0992', 'scored_0993'])
W=[k for k in best if len(best[k])<=(170 if k in GAP else 100) and len(best[k])>=45]
T0=lambda n:40*(n/50)**2
WT=[(1 if k in GAP else .12)/T0(len(best[k])) for k in W]; STAT=[0,0.0]
def job(n):
    r=random.Random(time.time_ns()+n)
    while time.time()<END:
        k=r.choices(W,WT)[0]; p=P[k]; b=best[k]; s=p.start_set; v=[x for x in dict.fromkeys(replay(p,b)) if x not in s]; T=sorted(p.targets)
        w=len(v)+len(s)+45; w=3 if w<=192 else 4 if w<=256 else 5; secs=max(5,min(END-time.time(),T0(len(b))*r.choice((.1,.1,.3,.3,1,3))))
        t=f"{k} {p.limit} {len(p.starts)} {' '.join(map(str,p.starts))} {len(T)} {' '.join(map(str,T))} {len(v)} {' '.join(map(str,v))}\\n"
        o=subprocess.run([f'./vsa{w}',str(secs),str(r.randrange(10**9)),str(r.choice((1.0,1.7,2.5))),str(r.choice((.15,.3,.5))),str(r.choice((.15,.35))),str(len(b)),str(r.choice((10,30)))],input=t,capture_output=True,text=True).stdout
        STAT[0]+=1; STAT[1]+=secs
        if STAT[0]%100==0: print(time.strftime('%H:%M'),'runs',STAT[0],'cpu-h %.2f'%(STAT[1]/3600),'total',sum(map(len,best.values())),flush=True)
        for l in reversed(o.split('\\n')):
            if l[:1]!='V': continue
            a=l.split()
            if int(a[2])>=len(best[k]): continue
            q=to_program(ValueSet(p,list(p.starts)+list(map(int,a[3:]))),tries=60,seed=1)
            if q and len(q)<len(best[k]) and is_valid(p,q):
                print('WIN',k,len(best[k]),len(q),[x for x in o.split('\\n') if x[:1]=='W'][-1:],'secs %.0f'%secs,flush=True); best[k]=q; open('wins.jsonl','a').write(json.dumps({'id':k,'p':q})+'\\n'); break
J=int(os.environ.get('JOBS',os.cpu_count()))
with ThreadPoolExecutor(J) as ex: list(ex.map(job,range(J)))
with open('submission.csv','w',newline='') as h:
    w=csv.writer(h); w.writerow(['id','program']); [w.writerow([k,json.dumps(best[k],separators=(',',':'))]) for k in P]
print('end',sum(map(len,best.values())))
'''
open(H+'/run.py','w').write(src); print(len(src))
