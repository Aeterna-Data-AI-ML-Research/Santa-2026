"""neutral.py : poor, unrelated start sets grown from nothing in a few seconds (gr1), for fair engine comparisons -> neutral.json {id:[values]}"""
import sys,subprocess,os,json
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P,feed_x,replay
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; B=rd(S+'live/best.csv'); PR=json.load(open(S+'prio.json'))
import statistics as st
bits=lambda k:[t.bit_length() for t in P[k].targets]
K=[k for k in B if 130<=len(B[k])<=175]
eq=[k for k in K if st.pstdev(bits(k))<1.2 and 37<=st.mean(bits(k))<=42]; mx=[k for k in K if st.pstdev(bits(k))>3 and 36<=st.mean(bits(k))<=46]
import random; random.seed(5); random.shuffle(eq); random.shuffle(mx); ids=eq[:12]+mx[:12]
def go(k):
    p=P[k]; r=B[k]; v=[y for y in dict.fromkeys(replay(p,r)) if y not in p.start_set]
    q=subprocess.run(['nice','-n','12',S+'gr1_test','14','3','5','.25','.8',str(len(r)),'10','0'],input=feed_x(p,v,[]),capture_output=True,text=True,env={**os.environ,'VSA_NM':'600','VSA_STAGE':'1','VSA_UP':'.6','VSA_PW':'2','VSA_RL':'0'})
    s=[l for l in q.stdout.split('\n') if l[:2]=='S ']
    if not s: return k,None
    x=list(map(int,s[-1].split()[2:])); return k,x[1:],x[0]-len(r),len(set(x[1:])&set(v)-set(p.targets))
o={}
with ThreadPoolExecutor(6) as ex:
    for r in ex.map(go,ids):
        if r[1]: o[r[0][-4:]]=r[1]; print(r[0][-4:],'eq' if r[0] in eq else 'mix',len(B[r[0]]),'start +%d'%r[2],'shared helpers',r[3],flush=True)
json.dump(o,open(S+'hl/neutral.json','w')); print(len(o))
