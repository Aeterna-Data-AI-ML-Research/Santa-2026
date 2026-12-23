import sys,random; 
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; B=rd(S+'best.csv'); RG=json.load(open(S+'rough.json')); LG=json.load(open(S+'lineage.json')); k='scored_'+sys.argv[1]; secs=float(sys.argv[2]); q=[]
for a in sys.argv[3:]:
    up,pw=a.split('/'); q.append((a,launch_x(P[k],LG[k][0][2],[],secs,77,.6,.1,.8,1,10,0,'vsw',{'VSA_NM':'600','VSA_UP':up,'VSA_PW':pw,'VSA_TR':'1','VSA_DG':'1','VSA_PN':'1'})))
print(k,len(B[k]),'targets',len(P[k].targets),'limit bits',P[k].limit.bit_length(),'start',len(LG[k][0][2]))
for a,x in q:
    o=x.stdout.read().split('\n'); T=[l.split() for l in o if l[:2]=='TR']; print(a,'mean shrunk length',[t[8] if len(t)>8 else t for t in T][:20]); print('   min',[t[-1] for t in T]); print('\n'.join('   '+l[:200] for l in o if l[:9] in('DG k call','DG saved ') or l[:1]=='E'))
