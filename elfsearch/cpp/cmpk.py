import sys; sys.argv=['x','1','1','a']
from rough import *
q=[]
for k in ('scored_0629','scored_0733','scored_0438'):
    v=[x for x in dict.fromkeys(replay(P[k],R0[k])) if x not in P[k].start_set]; q.append((k,launch_x(P[k],v,[],10,3,1,.3,.7,1,10,0,'vskc',{'VSA_NM':'150'})))
for k,x in q: o=x.stdout.read().split('\n'); print(k,[l for l in o if l[:4]in('MISS','EXTR','BADV')][:4],[l for l in o if l[:7]=='CMP via'][-1:]+[l for l in o if l[:7]=='CMP sca'][-1:])
