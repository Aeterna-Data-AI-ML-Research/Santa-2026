"""Freeze a history split without consulting successor instruction counts."""
import csv, json, sys, hashlib, random
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parent
sys.path.insert(0,str(root))
from compare import read_puzzles, ElfVM, encode
def read_csv(src):
    return {r['id']:json.loads(r['program']) for r in csv.DictReader(open(src))}
def main():
    archive=read_csv(Path(sys.argv[1]))
    live=read_csv(root.parent/'submission_124472.csv')
    puzzles=read_puzzles(root/'puzzles.csv',live)
    eligible=sorted(k for k,v in archive.items() if 140<=len(v)<=240 and len(puzzles[k].targets)>=28 and k!='scored_0345')
    random.Random(6171).shuffle(eligible)
    splits={'study':['scored_0345']+eligible[:49],'train':eligible[49:149],'val':eligible[149:169]}
    assert len(set(sum(splits.values(),[])))==170
    selected={}
    for k in sum(splits.values(),[]):
        ElfVM.verify(puzzles[k],archive[k])
        ElfVM.verify(puzzles[k],live[k])
        selected[k]=archive[k]
    assert selected['scored_0345']==json.load(open(root/'runs/0345_nov20.json'))
    data=dict(splits=splits,archive_sha=hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest(),programs=selected)
    (here/'fixtures.json').write_text(json.dumps(data,separators=(',',':')))
    for name,ids in splits.items():
        print(name,len(ids),sum(len(archive[k]) for k in ids),sum(len(live[k]) for k in ids),sum(len(live[k])<len(archive[k]) for k in ids))
if __name__=='__main__':main()
