"""slowmac.py WORKERS SECS END_EPOCH ids [KEY=V..] : slow cooling from scratch on the Mac; a shorter set is scheduled, refereed and merged into live/best.csv when the run ends"""
import sys,json,time,subprocess,threading
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; A=json.load(open(S+'starts_all.json'))
W,T,END=int(sys.argv[1]),float(sys.argv[2]),float(sys.argv[3]); Q=['scored_'+x for x in sys.argv[4].split(',')]; X=dict(x.split('=') for x in sys.argv[5:]); HI=float(X.pop('HI',5)); LO=float(X.pop('LO',.25)); A40=float(X.pop('A40',14.5)); A60=float(X.pop('A60',6)); ENG=X.pop('ENG','vslow'); SEED=int(X.pop('SEED',5000)); L=threading.Lock(); N=[0]
def work():
    while True:
        with L:
            if not Q or END-time.time()<T*1.25: return
            k=Q.pop(0); N[0]+=1; s=SEED+N[0]
        b=len(rd(S+'best.csv')[k]); t0=time.time(); v=A[k][0][3] if A.get(k) else [x for x in dict.fromkeys(replay(P[k],rd(S+'best.csv')[k])) if x not in P[k].start_set]
        q=launch_x(P[k],v,[],T,s,HI,LO,.8,b,10,0,ENG,{'VSA_NM':'600','VSA_STAGE':'1','VSA_UP':'.6','VSA_PW':'2','VSA_RL':'0','VSA_TR':'1',**X}); o=[]; c=0; stop=''
        for l in q.stdout:          # stop a run whose length is far above the record at 40% or 60% of its time (correlation with the end .65 and .84)
            o.append(l.rstrip('\n'))
            if l[:3]=='TR ' and not stop:
                c+=1; d=float(l.split()[8])-b
                if not any(y[:2]=='V ' and int(y.split()[2])<b for y in o) and ((c==8 and d>A40) or (c==12 and d>A60)): stop='stopped at %d%%, %+.1f'%(5*c,d); q.terminate()
        q.wait()
        z=[l.split() for l in o if l[:2]=='S ']; tr=[l.split() for l in o if l[:3]=='TR ']; m=int(z[-1][2]) if z else 999; w=sorted({l for l in o if l[:2]=='V ' and int(l.split()[2])<b},key=lambda l:int(l.split()[2]))
        if w: m=min(m,int(w[0].split()[2]))
        with L: print(time.strftime('%H:%M'),'run',k,b,stop or 'end %+d'%(m-b),'seed',s,'wall %d'%(time.time()-t0),' '.join(x[2]+':'+x[8] for x in tr[::4]),flush=True)
        if w:
            f=S+f'slow_{k}_{s}.txt'; open(f,'w').write('\n'.join(w)+'\n')
            with L: print(subprocess.run([sys.executable,HERE+'/fit.py',f,'60','1','2'],capture_output=True,text=True).stdout,subprocess.run([sys.executable,HERE+'/merge_wins.py',HERE+'/fit_wins.jsonl'],capture_output=True,text=True).stdout,flush=True)
        elif z: open(S+'slow_ends.jsonl','a').write(json.dumps({'id':k,'n':m,'vals':list(map(int,z[-1][3:]))})+'\n')
H=[threading.Thread(target=work) for _ in range(W)]; [h.start() for h in H]; [h.join() for h in H]; print('done')
