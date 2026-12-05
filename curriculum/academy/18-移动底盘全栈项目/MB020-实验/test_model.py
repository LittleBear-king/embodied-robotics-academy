import itertools
import json
import unittest
from pathlib import Path
from model import bom,budget,evaluate,sequence

class Tests(unittest.TestCase):
    def test_cases(self):
        data=json.loads(Path(__file__).with_name('cases.json').read_text())
        a,b,c,d=map(evaluate,data.values())
        self.assertEqual(('paper_bound_meets',['4','12'],True),(a['budget'],a['interval'],a['paper_packet_complete']))
        self.assertEqual(('precedence_mismatch',['4','12'],False),(b['sequence'],b['interval'],b['paper_packet_complete']))
        self.assertEqual(('paper_bound_indeterminate',['2','10'],False),(c['budget'],c['interval'],c['paper_packet_complete']))
        self.assertEqual(('role_source_or_revision_mismatch','uncovered'),(d['bom'],d['budget']))
    def test_independent_budget(self):
        options=((-2,-1),(-1,1),(0,0),(0,2))
        count=0
        for a,b,ca,cb,m in itertools.product(options,options,range(-2,3),range(-2,3),range(4)):
            samples=[5+ca*x+cb*y-2*z+2*z for x,y,z in itertools.product(range(a[0],a[1]+1),range(b[0],b[1]+1),range(-2,3))]
            ok=any(x>=m for x in samples)
            bad=any(x<m for x in samples)
            name=('paper_bound_indeterminate' if ok and bad else 'paper_bound_meets' if ok else 'paper_bound_excludes')
            self.assertEqual((name,(min(samples),max(samples))),budget(5,(('a',ca),('b',cb),('z',-2),('z',2)),{'a':a,'b':b},m))
            count+=1
        self.assertEqual(1600,count)
    def test_permutations(self):
        well={('freeze',p,q,'overlay','budget','review') for p,q in (('datum','parts'),('parts','datum'))}
        for p in itertools.permutations(('freeze','datum','parts','overlay','budget','review')):
            self.assertEqual('paper_order_ok' if p in well else 'precedence_mismatch',sequence(p))
    def test_negative_cases(self):
        self.assertEqual('stage_set_mismatch',sequence(('freeze',)*6))
        self.assertEqual('role_set_mismatch',bom([('chassis','print','A')]*4,'A'))
        self.assertEqual(('uncovered',None),budget(1,(('x',1),),{},2))
        self.assertEqual(('uncovered',None),budget(1,(('x',1),('x',-1)),{},2,False))
        self.assertEqual(('invalid_interval',None),budget(1,(('x',1),),{'x':(2,1)},2))
