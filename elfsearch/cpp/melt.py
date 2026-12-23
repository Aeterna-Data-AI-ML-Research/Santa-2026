import sys,json,re
from concurrent.futures import ThreadPoolExecutor
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; B=rd(S+'best.csv'); A=json.load(open(S+'starts_all.json')); secs=float(sys.argv[1])
def go(j):
    k,hi,up=j; v=A[k][0][3]; o=launch_x(P[k],v,[],secs,77,hi,.08,.8,len(B[k]),10,0,'vsr',{'VSA_NM':'600','VSA_STAGE':'1','VSA_MS':'25','VSA_UP':str(up),'VSA_PW':'2','VSA_CY':'1','VSA_RL':'0','VSA_TR':'1'}).stdout.read().split('\n')
    s=[l.split() for l in o if l[:2]=='S ']; T=[(m[1],m[2]) for l in o for m in [re.match(r'TR s (\S+) n .* shr (\S+) min',l)] if m]; w=set(map(int,s[-1][3:])); return k,hi,up,len(B[k]),len(v),int(s[-1][2]),round(len(w&set(v))/len(w|set(v)),2),[t[1] for t in T][::3]
with ThreadPoolExecutor(3) as ex:
    for r in ex.map(go,[('scored_0174',2.,.6),('scored_0105',2.,.6),('scored_0576',2.,.6)]): print('%s hi %s up %s | record %d start %d end %d | shared with start %s | level by phase %s'%r,flush=True)
