import sys,re,os,json,threading,ast
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import P,rd
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
src=open('/Volumes/pics/kaggle/santa/elfsearch/cpp/farm/farm_master.py').read()
fn=[n for n in ast.parse(src).body if isinstance(n,ast.FunctionDef) and n.name=='chain_step'][0]
code=ast.get_source_segment(src,fn)
F=S+'cwtest/'; LIVE=S+'live/'; L=threading.Lock(); logs=[]
def log(*a): logs.append(' '.join(map(str,a)))
exec(code)
d=[json.loads(l) for l in open(S+'farm/ends0.jsonl')]; d=[x for x in d if 'bench=own0' in str(x.get('tag'))][0]; k=d['id']; b=d['b']
open(F+'queue.txt','w').write('OLD LINE\n')
s=['S',k,str(b)]+[str(x) for x in d['vals']]
chain_step(k,b,s,{'tag':'arm=walk bench=cw chain=10 try=3'},10)            # came back: 9 left
chain_step(k,b,['S',k,str(b+1)]+s[3:],{'tag':'arm=walk bench=cw chain=9 try=4'},9)   # did not come back: retry, still 9
chain_step(k,b,s,{'tag':'arm=walk bench=cw chain=6 try=9'},6)             # 5 left: far5 lines
chain_step(k,b,s,{'tag':'arm=walk bench=cw chain=1 try=20'},1)            # end: far10 lines
chain_step(k,b,['S',k,str(b+2)]+s[3:],{'tag':'arm=walk bench=cw chain=4 try=60'},4)  # give up
chain_step(k,b+1,s,{'tag':'arm=walk bench=cw chain=4 try=6'},4)           # record changed
print(open(F+'queue.txt').read()); print(logs); print(sorted(os.listdir(F+'feeds')))
own=S+'farm/feeds/own0_%s.txt'%k[-4:]
if os.path.exists(own): print('same feed text as mkown0:',open(own).read()==open(F+'feeds/cw_%s_%d.txt'%(k[-4:],b)).read())
print(open(F+'chain.jsonl').read()[:160])
