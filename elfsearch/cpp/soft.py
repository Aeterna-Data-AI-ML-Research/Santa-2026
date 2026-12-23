"""soft.py WORKERS SECS ids : hover level of a run above the record, as a measure of how weak the record is"""
import sys,os,json,random,re,statistics as st
from concurrent.futures import ThreadPoolExecutor
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; B={k:len(v) for k,v in rd(S+'best.csv').items()}; A=json.load(open(S+'starts_all.json'))
def level(k,secs,seed,binary='vsr',env={}):
    x=random.Random(f'{k}{seed}').choices(A[k],[z[2] for z in A[k]])[0]; o=launch_x(P[k],x[3],[],secs,500+seed,.3,.08,.8,B[k],10,0,binary,{'VSA_NM':'600','VSA_TR':'1','VSA_STAGE':'1',**env}).stdout.read().split('\n')
    T=[float(m[1]) for l in o for m in [re.match(r'TR .* shr (\S+) min',l)] if m and float(m[1])>0]; e=[l for l in o if l[:1]=='E'][-1].split(); return st.mean(T[6:16])-B[k],int(e[e.index('min')+1])-B[k],x[0]-B[k]
if __name__=='__main__':
    W,secs=int(sys.argv[1]),float(sys.argv[2]); ids=['scored_'+x for x in sys.argv[3].split(',')]
    with ThreadPoolExecutor(W) as ex: Z=list(ex.map(lambda j:(j[0],level(*j)),[(k,secs*(max(B[k],60)/130)**1.5,s) for s in (1,2) for k in ids]))
    R={k:[z[1] for z in Z if z[0]==k] for k in ids}
    for k in sorted(ids,key=lambda k:st.mean(r[0] for r in R[k])/B[k]): print(k[-4:],B[k],'level %+.1f%%'%(100*st.mean(r[0] for r in R[k])/B[k]),'two runs',' '.join('%+.1f'%(100*r[0]/B[k]) for r in R[k]),'end',[r[1] for r in R[k]],'start',[r[2] for r in R[k]])
    a=[R[k][0][0]/B[k] for k in ids]; b=[R[k][1][0]/B[k] for k in ids]; ma,mb=st.mean(a),st.mean(b); print('repeatability (correlation of the two runs) %.2f'%(sum((x-ma)*(y-mb) for x,y in zip(a,b))/(st.pstdev(a)*st.pstdev(b)*len(a))))
