import json,random,subprocess,sys
from run_vsa import *
A=json.load(open('/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/pool.json'))
r=random.Random(5); J=[(k,sorted(A[k][0])) for k in r.sample([k for k in A if 150<=len(A[k][0])<=260],60)]; J=[j for j in J if len(j[1])>=180]
def fd(k,v): s=starts_of(P[k]); t=list(P[k].targets); return ' '.join(map(str,[k,P[k].limit,len(s),*s,len(t),*t,len(v),*v]))+'\n'
h=[subprocess.Popen(['nice','-n','12','./sched',sys.argv[1],str(i+1)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) for i in range(2)]
for i,q in enumerate(h): q.stdin.write(''.join(fd(*j) for j in J[i::2])); q.stdin.close()
ok=f=0; tt=[]; pk=[]
for q in h:
    for l in q.stdout.read().split('\n'):
        if l[:1]=='P':
            x=l.split('|')[1].split(); pr=[[x[i],*map(int,x[i+1:i+4])] for i in range(0,len(x),4)]; k=l.split()[1]
            assert is_valid(P[k],pr) and len(pr)<=int(l.split()[2]),(k,l[:60]); ok+=1; tt.append(float(l.split()[4]))
        elif l[:1]=='F': f+=1; pk.append((l.split()[1][-4:],int(l.split()[2]),int(l.split()[3])))
print('sets',len(J),'fit',ok,'failed',f,pk,'cpu max %.1f mean %.1f'%(max(tt or [0]),sum(tt)/max(1,len(tt))))
