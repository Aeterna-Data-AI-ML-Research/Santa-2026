"""Execute the actual generated notebook with local copies of both attached inputs."""
from common import *
import contextlib
preview='--preview' in sys.argv
local=Path('/private/tmp/elf-3h/preview') if preview else S
build=local/'kaggle' if preview else ROOT/'santa_dev20/kaggle'
package=json.loads((local/'package.json').read_text())
metadata=json.loads((build/'kernel-metadata.json').read_text())
assert metadata['is_private'] and metadata['id_no']==151946065 and metadata['id']=='moranzavdi/santa-2026-compact-basis-dev20'
out=Path(tempfile.mkdtemp(prefix='elfsession-',dir='/private/tmp/elf-3h'))
ns={}
nb=build/metadata['code_file']
print('Notebook output',out,flush=True)
for i,c in enumerate(json.loads(nb.read_text())['cells']):
    if c['cell_type']!='code':continue
    src=''.join(c['source']).replace('/kaggle/working',str(out)).replace('/kaggle/input/competitions/santa-2026/puzzles.csv',str(DATA)).replace("Path('/kaggle/input')","Path('/private/tmp/hw-greedy')")
    if '--dev20' in sys.argv:
        src=src.replace('RUN_COMPACT_REFERENCE = False','RUN_COMPACT_REFERENCE = True')
        src=src.replace('from IPython.display import Markdown, display','Markdown = str\n    display = print')
    print('Test cell',i,flush=True)
    exec(compile(src,'cell-'+str(i),'exec'),ns)
csvdata=(out/'submission.csv').read_bytes()
assert csvdata==(local/'verified.csv').read_bytes()
assert hashlib.sha256(csvdata).hexdigest()==package['sha256']
verify_portfolio(DATA,csvdata,package['score'])
audit=json.loads((out/'strategy_evaluation.json').read_text())
assert len(audit['session_trials'])==4 and len(audit['rows'])==33
for t in audit['session_trials']:
    checked=validate('scored_0345',t['program'])
    assert checked['steps']==t['steps']
result=dict(at=stamp(),directory=str(out),notebook=hashlib.sha256(nb.read_bytes()).hexdigest(),
            score=package['score'],sha256=package['sha256'],trials=[e['steps'] for e in audit['session_trials']])
if '--dev20' in sys.argv:
    programs=json.loads((out/'dev20_programs.json').read_text())
    assert len(programs)==20 and len({r['id'] for r in programs})==20
    assert (out/'dev20_report.md').is_file()
    result['dev20_total']=sum(len(replay(refs[e['id']],e['program'])) for e in programs)
    atomic(local/'dev20_test.json',result)
else:atomic(local/'local_test.json',result)
print(result)
