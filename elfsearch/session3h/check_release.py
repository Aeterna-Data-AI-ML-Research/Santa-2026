"""Validate locally executed and downloaded Kaggle artifacts without submitting anything."""
from session import *
import argparse

slug='moranzavdi/santa-2026-compact-basis-dev20'
def check_settings(folder):
    meta=json.loads((folder/'kernel-metadata.json').read_text())
    assert meta['id']==slug and int(meta['id_no'])==151946065 and meta['is_private']
    assert not meta['enable_internet'] and not meta['enable_gpu']
    assert meta['competition_sources']==['santa-2026']
    assert meta['dataset_sources']==['sefacicek46/santa-2026-hyperwalk-programs-127988']
    nb=folder/meta['code_file']
    cells=[(c['cell_type'],''.join(c['source']).strip()) for c in json.loads(nb.read_text())['cells']]
    return nb,cells

def check_runs(root,payload,expected):
    assert (root/'submission.csv').read_bytes()==payload
    verify_portfolio(DATA,payload,expected)
    programs=read_csv(root/'submission.csv')
    assert len(programs)==1000 and sum(len(replay(refs[k],v)) for k,v in programs.items())==expected
    audit=json.loads((root/'strategy_evaluation.json').read_text())
    assert audit['puzzle']=='scored_0345' and audit['frozen_runs']==111
    assert len(audit['rows'])==33 and len(audit['session_trials'])==4
    assert audit['session_score']==expected
    assert {t['engine'] for t in audit['session_trials']}=={'deep','neural','hybrid','value'}
    assert len({(t['case'],t['engine']) for t in audit['rows']})==33
    summary={}
    for t in audit['rows']+audit['session_trials']:
        v=validate('scored_0345',t['program'])
        assert t['steps']==v['steps'] and v['peak']==t['peak']
        if improving(v):
            print('Review potential new focus saving',root,t['engine'],v)
            if v['steps']<len(programs['scored_0345']):raise ValueError('Improved program requires full portfolio review')
        key=t.get('case','adaptive')
        summary.setdefault(key,{})[t['engine']]=v['steps']
    return summary

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('--remote-version',type=int)
    cli.add_argument('--source',type=Path)
    args=cli.parse_args()
    nb,cells=check_settings(ROOT/'santa_dev20/kaggle')
    package=json.loads((S/'package.json').read_text())
    local=json.loads((S/'local_test.json').read_text())
    assert not package['preview'] and local['notebook']==hashlib.sha256(nb.read_bytes()).hexdigest()
    check=json.loads((S/'checkpoint.json').read_text())
    assert check['final_search_check'] and check['runs']==package['events']==len(history())
    assert json.loads((S/'running.json').read_text())['complete']
    verified=(S/'verified.csv').read_bytes()
    assert verified==(S/'candidate.csv').read_bytes()
    sha=hashlib.sha256(verified).hexdigest()
    assert sha==local['sha256']==package['sha256']==check['sha256']
    assert local['score']==package['score']==check['score']
    checks={'score':package['score'],'sha256':sha,'notebook_sha256':local['notebook'],'cells':len(cells),'puzzles':1000}
    checks['local']=check_runs(Path(local['directory']),verified,local['score'])
    if args.remote_version:
        assert args.source
        _,remote=check_settings(args.source)
        assert remote==cells,'Downloaded notebook differs from tested source'
        output=Path('/private/tmp')/f'santa-strategy-kaggle-v{args.remote_version}'
        checks.update(remote_version=args.remote_version,remote=check_runs(output,verified,local['score']))
    checks['at']=stamp()
    atomic(S/('remote_check.json' if args.remote_version else 'release_check.json'),checks)
    print('All checks passed',checks['at'],checks['score'],checks['sha256'],checks['cells'],'cells')
    for source in ('local','remote'):
        if source in checks:print(source,'live',set(checks[source]['live'].values()),'adaptive',checks[source]['adaptive'])
if __name__=='__main__':main()
