from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json,unittest
from model import replay,evidence,scheduling

class Test(unittest.TestCase):
    def test_fixed(self):
        c=json.loads(Path(__file__).with_name('cases.json').read_text())
        r=replay(c)
        self.assertEqual([(s[0],m[0]) for _,s,m in r],[
          ('on_time','match'),('late','match'),('on_time','mismatch'),('late','mismatch'),
          ('unknown','unknown'),('on_time','unknown'),('on_time','unknown'),
          ('unknown','match'),('pending','unknown')])
        self.assertEqual([(r[i][1][1],r[i][1][2],r[i][2][2]) for i in range(4)],
                         [(0,2,0),(4,6,0),(0,2,1),(4,6,1)])
    def test_time_and_model_orthogonal(self):
        for wait,length,deadline,err in product(range(4),range(1,4),range(1,6),(-1,0,1)):
            r=0;b=wait; c=b+length
            rows=[[c+i,c+i+1,(-1)**i*2] for i in range(length)]
            expected=F(4)+(length%2)
            item={'era':'a','usable':True,'states':[c,4,c+length,expected+err],'holds':rows}
            self.assertEqual(evidence(12,'a',item),('match' if err==0 else 'mismatch',expected,err))
            # Closed release window via explicit set membership, no replay path.
            self.assertEqual(scheduling(r,deadline,12,'a',{'era':'a','begin':b,'finish':c}),
                             ('on_time' if c in range(r,deadline+1) else 'late',wait,wait+length))
    def test_empty_or_wrong_horizon(self):
        self.assertEqual(scheduling(0,5,6,'a',{'era':'a','begin':2,'finish':None}),('unknown',None,None))
        self.assertEqual(evidence(9,'a',{'era':'a','usable':True,'states':[1,0,5,2],'holds':[[1,2,1],[3,5,1]]}),('unknown',None,None))
        with self.assertRaises(ValueError):scheduling(0,3,4,'a',{'era':'a','begin':2,'finish':1})
    def test_misaligned_naive(self):
        c=json.loads(Path(__file__).with_name('cases.json').read_text())
        z=c['capture'][1][1]['model']
        self.assertEqual(evidence(42,'E',z),('match',4,0))
        guessed_with_release=F(z['states'][1])+F(2,2)*(z['states'][2]-4)
        self.assertEqual(F(z['states'][3])-guessed_with_release,-6)
