"""pubbest.py BEST.csv PATH.. (our own notebook's folder is skipped) : total of the best complete public file, total of the union of all public programs, and our lead over that union.
Writes live/pubbest.json {"best_file":..,"best_total":..,"union_total":..,"ours":..,"lead":..,"lead_ids":{id:[ours,public]}}"""
import sys,os,re,json,csv,time
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import merge as M
from multiprocessing import Pool
if __name__=='__main__':
    base=sys.argv[1]; cur={r[0]:json.loads(r[1]) for r in csv.reader(open(base)) if r[0] in M.PZ}
    big={k:10**9 for k in M.PZ}; files=[]
    for p in sys.argv[2:]:
        for d,_,fs in os.walk(p,followlinks=True):
            files+=[os.path.join(d,x) for x in fs if not x.startswith('._') and 'moranzavdi' not in d and re.search(r'\.(csv|json|jsonl|ndjson|gz|zip|txt|ipynb|log|py|out|prog)$',x.lower()) and os.path.getsize(os.path.join(d,x))<4e8]
    un={}; bf=(10**9,''); 
    with Pool(3) as P:
        for f,n,best,e in P.imap_unordered(M.scan,[(f,big) for f in files]):
            for k,v in best.items():
                if len(v)<un.get(k,10**9): un[k]=len(v)
            if len(best)==1000:
                t=sum(map(len,best.values()))
                if t<bf[0]: bf=(t,'/'.join(f.split('/')[-3:]))
    ours=sum(map(len,cur.values())); ut=sum(min(un.get(k,10**9),10**6) for k in M.PZ) if len(un)==1000 else None
    lead={k:[len(cur[k]),un[k]] for k in cur if k in un and len(cur[k])<un[k]}; behind={k:[len(cur[k]),un[k]] for k in cur if k in un and len(cur[k])>un[k]}
    o={'time':time.strftime('%H:%M'),'best_file':bf[1],'best_total':bf[0],'union_total':ut,'ours':ours,'lead':sum(b-a for a,b in lead.values()),'lead_ids':lead,'behind':behind}
    json.dump(o,open('live/pubbest.json','w')); print('best public file',bf[0],bf[1],'| union of all public',ut,'| ours',ours,'| our lead',o['lead'],'on',len(lead),'puzzles | behind on',len(behind))
