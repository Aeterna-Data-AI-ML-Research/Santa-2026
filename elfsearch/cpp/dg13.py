import sys; sys.argv=['x','1','1','a']
from rough import *
q=[]
for k in ('scored_0629','scored_0438','scored_0733'):
    v=[x for x in dict.fromkeys(replay(P[k],R0[k])) if x not in P[k].start_set]; q.append((k,launch_x(P[k],v,[],12,3,.6,.3,.7,1,10,0,'vsk',{'VSA_INC':'1','VSA_NM':'150','VSA_DG':'1','VSA_CL':'30','VSA_CDM':'5'})))
for k,x in q: print(k,len(N[k]),'limit bits',P[k].limit.bit_length()); print('\n'.join(l[:420] for l in x.stdout.read().split('\n') if l[:5]=='TABLE'))
