"""old worker on 2 slots -> self-update to the new one -> 4 slots -> 1 slot, against a dummy server; the 'engine' is a 3 s sleep. Times are shortened in both copies."""
import os,sys,json,time,threading,subprocess,hashlib,shutil,tempfile
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
H=os.path.dirname(os.path.abspath(__file__)); d=tempfile.mkdtemp(dir=H); fast=lambda s:s.replace('time.sleep(60)','time.sleep(1)').replace('time.sleep(30)','time.sleep(1)').replace('time.sleep(20)','time.sleep(.3)').replace('lag*n','0').replace('3*n','0').replace("else 30)","else 1)")
old=fast(open('/Volumes/pics/kaggle/santa/elfsearch/cpp/backup/worker_before_slots.py').read()); new=fast(open(H+'/worker.py').read())
open(d+'/worker.py','w').write(old); open(d+'/vslow4','w').write('#!/bin/bash\nread x; sleep 3; echo "E done"\n'); os.chmod(d+'/vslow4',0o755)
V=hashlib.sha256(new.encode()).hexdigest()[:8]; want=[None]; force=[False]; given=set(); res=[]; vers=[]; N=[0]; slots=[]
class Q(BaseHTTPRequestHandler):
    def log_message(s,*a): pass
    def out(s,b): s.send_response(200); s.send_header('Content-Length',str(len(b))); s.end_headers(); s.wfile.write(b)
    def do_GET(s): s.out(new.encode())
    def do_POST(s):
        r=json.loads(s.rfile.read(int(s.headers['Content-Length'])))
        if s.path=='/job':
            vers.append(r['ver'])
            if force[0] and r['ver']!=V: return s.out(b'{"update":true,"wait":1}')
            N[0]+=1; given.add(N[0]); return s.out(json.dumps({'job':N[0],'id':'x','w':4,'argv':[3,1],'env':{},'best':100,'a40':9,'a60':9,'feed':'x\n'}).encode())
        if s.path=='/result': res.append(r['job']); return s.out(b'{}')
        slots.append(r['slots']); s.out(json.dumps({'ver':V,**({'slots':want[0]} if want[0] else {})}).encode())
sv=ThreadingHTTPServer(('127.0.0.1',0),Q); threading.Thread(target=sv.serve_forever,daemon=True).start()
p=subprocess.Popen([sys.executable,d+'/worker.py'],env={**os.environ,'MASTER':'http://127.0.0.1:%d'%sv.server_port,'NAME':'t','SLOTS':'2','TOKEN':'x'},stdout=open(d+'/log','w'),stderr=subprocess.STDOUT)
run=lambda:len(given-set(res)); ok=[]
def chk(n,c): ok.append(c); print('ok  ' if c else 'FAIL',n)
def peak(s): m=0; e=time.time()+s; 
def peak(s):
    m=0; e=time.time()+s
    while time.time()<e: m=max(m,run()); time.sleep(.1)
    return m
chk('old worker runs 2 at once',peak(4)==2); force[0]=True; time.sleep(6); chk('updated itself to the new version',vers[-1]==V); chk('no run lost in the update',peak(1)<=2)
chk('still 2 without an instruction',peak(4)==2); want[0]=4; time.sleep(2); chk('goes to 4',peak(5)==4 and slots[-1]==4); want[0]=1; time.sleep(5); chk('goes down to 1',peak(5)==1); want[0]=10**6; time.sleep(3); chk('never above the CPU count',peak(5)==os.cpu_count())
want[0]=1; time.sleep(5); chk('every finished run reported once',len(res)==len(set(res)) and run()<=1); p.kill(); print(open(d+'/log').read()[-900:] if not all(ok) else 'all passed'); shutil.rmtree(d)
