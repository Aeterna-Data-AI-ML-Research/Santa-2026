from session import *
k='scored_0345'
bank=json.loads((BANK/(k+'.json')).read_text())
for mode in ['deep','neural']:
 for seed in [24680,24681]:
  source=encode(puzzles[k],base[k])+str(len(bank))+'\n'
  for e in bank:
    source+=str(len(e['program']))+'\n'+''.join(' '.join(map(str,s))+'\n' for s in e['program'])
  with tempfile.TemporaryDirectory(dir=B) as folder:
   r=subprocess.run([str(B/'engine.test'),mode,'3',str(seed),folder,str(S/'value.txt')],cwd=SIX,input=source,capture_output=True,text=True,timeout=12,check=True)
   prog=decode(puzzles[k],base[k],r.stdout);v=validate(k,prog)
   stats={key:int(x) for key,x in re.findall(r'(\w+)=(\d+)',r.stderr)}
   print(mode,seed,v,{k:v for k,v in stats.items() if k.startswith('helper') or k.startswith('union')})
   for item in parse_bank((Path(folder)/'bank').read_text()):validate(k,item)
   record(S/'smoke.jsonl',dict(id=k,seed=seed,engine=mode,stats=stats,program=prog,**v))
   assert stats['synth']==int(seed==24681) and (seed==24680 or stats['helper_tries']>0)
