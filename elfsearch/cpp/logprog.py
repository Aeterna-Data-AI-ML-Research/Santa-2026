"""logprog.py TAG files.. : print the JSON object that follows TAG on each log line; reads both the live (plain) and the finished (JSON stream) Kaggle log format"""
import sys,json,re
for f in sys.argv[2:]:
    t=open(f,errors='ignore').read()
    try: lines=''.join(x.get('data','') for x in json.loads(t[t.index('[{'):])).split('\n')
    except Exception: lines=t.split('\n')
    for l in lines:
        m=re.search(sys.argv[1]+r' (\{.*\})',l)
        if m:
            try: json.loads(m[1]); print(m[1])
            except Exception: pass
