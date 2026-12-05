from pathlib import Path
from itertools import permutations,product
import json,unittest
from model import calibrate,seal,walk,blind

def course():
    base=Path(__file__).parent
    return [json.loads((base/p).read_text()) for p in ('train.json','holdout.json')]

class Test(unittest.TestCase):
    def test_lock_and_blind(self):
        card,book=course()
        f=calibrate(card)
        self.assertEqual(f['radius'],['2','1'])
        mark=seal(f)
        self.assertEqual(blind(f,mark,book),{
            'turn_then_move':('pass','0','0',('0','2','1')),
            'move_then_turn':('pass','0','0',('2','0','1')),
            'full_loop':('pass','0','0',('0','0','4')),
            'wrong_inner_point':('fail','1','0',('2','-2','1'))})
        self.assertEqual(mark,seal(f))
        with self.assertRaises(ValueError): blind(dict(f,radius=['2','2']),mark,book)
        with self.assertRaises(ValueError): blind(dict(f,axis_cap='4'),mark,book)
    def test_lineage(self):
        f=calibrate(course()[0]); w=seal(f)
        for book in ((('fake','train-01',[(1,2)],[(2,0,0)]),),
                     (('first','same',[(1,2)],[(2,0,0)]),('second','same',[(1,2)],[(2,0,0)]))):
            with self.assertRaises(ValueError):blind(f,w,book)
    def test_step_oracle(self):
        params=calibrate(course()[0])
        for script in product(((1,2),(-1,-2),(-1,2),(1,-2)),repeat=4):
            z=0j;a=0;expected=[]
            for step in script:
                if step==(-1,2):a+=1
                elif step==(1,-2):a-=1
                else:z+=(2 if step==(1,2) else -2)*(1j**(a%4))
                expected.append((z.real,z.imag,a))
            self.assertEqual(list(walk(script,params)),expected)
    def test_absent_scope(self):
        with self.assertRaises(ValueError):calibrate({'K':4,'samples':[['s',0,1,1,0]]})
        card,_=course();f=calibrate(card)
        with self.assertRaises(ValueError):list(walk([(1,1)],f))
