"""Protocol and end-to-end regression tests. No public solver required."""
import json
import tempfile
import unittest
import subprocess
from pathlib import Path

from compare import ROOT, ElfVM, decode, read_puzzles, run_one, replay, load_puzzle

class EngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.engine = Path(cls.tmp.name) / 'engine'
        subprocess.run(['clang++','-std=c++20','-O3',str(ROOT/'residual.cpp'),'-o',str(cls.engine)],check=True)
        cls.p = read_puzzles(ROOT/'puzzles.csv',['scored_0345'])['scored_0345']
        cls.ref = load_puzzle(ROOT/'puzzles.csv',cls.p.id)
        cls.prog = min((r['program'] for r in json.loads((ROOT/'runs/step1_greedy.json').read_text())
                        if r['instance']=='real' and r['real_id']==cls.p.id),key=len)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_no_budget(self):
        self.assertEqual(run_one(self.p,self.prog,self.engine,[],0,77)['program'],self.prog)

    def test_invalid_output(self):
        for text in ('R scored_0345 450 100\n', 'R wrong 450 0\n','R scored_0345 450 1\n+ 0 0 99\n'):
            with self.assertRaises(ValueError):
                ElfVM.verify(self.p,decode(self.p,self.prog,text))

    def test_unallocated_sets_do_not_count(self):
        self.assertIs(decode(self.p,self.prog,'U scored_0345 450 1 13\n'),self.prog)

    def test_structural_restart(self):
        result = run_one(self.p,self.prog,self.engine,[],2,77)
        self.assertLess(result['steps'],len(self.prog))
        self.assertLessEqual(result['peak'],48)
        a,b = set(replay(self.ref,self.prog)),set(replay(self.ref,result['program']))
        self.assertGreaterEqual(len(a-b),5)
        self.assertGreaterEqual(len(b-a),2)

if __name__=='__main__':
    unittest.main()
