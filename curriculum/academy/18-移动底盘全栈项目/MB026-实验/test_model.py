import itertools
import unittest
from model import decode

def code(n):
    n%=4
    return f'{n ^ (n>>1):02b}'

class Tests(unittest.TestCase):
    def test_valid_oracle(self):
        count=0
        for start,length in itertools.product(range(4),range(1,8)):
            for ds in itertools.product((-1,1),repeat=length):
                phase=start
                stream=[code(phase)]
                a_rise=0
                for delta in ds:
                    a_rise+=delta*((delta==1 and phase%4==1) or (delta==-1 and phase%4==0))
                    phase+=delta
                    stream.append(code(phase))
                r=decode(stream)
                self.assertEqual((phase-start,phase//2-start//2,a_rise),(r['x4'],r['x2_A'],r['x1_A_rise']))
                self.assertEqual((length,1,False),(r['legal'],r['anchors'],r['known_discontinuity']))
                count+=1
        self.assertEqual(1016,count)
    def test_gaps_and_opposites(self):
        for n,m in itertools.product(range(4),repeat=2):
            for gap in (None,'2x'):
                a=decode([code(n),gap,code(m)])
                self.assertEqual((0,0,2,True),(a['x4'],a['opposite'],a['anchors'],a['known_discontinuity']))
        for i,d in itertools.product(range(4),(-1,1)):
            a=decode([code(i),code(i+2),code(i+2+d)])
            self.assertEqual((1,1,d,True),(a['opposite'],a['legal'],a['x4'],a['known_discontinuity']))
    def test_counterexamples(self):
        a=decode(['00','10','00'])
        self.assertEqual((0,0,-1),(a['x4'],a['x2_A'],a['x1_A_rise']))
        b=decode(['00','00'])
        self.assertEqual((0,1,False),(b['x4'],b['repeat'],b['known_discontinuity']))
        c=decode(['00','11','10','00'])
        self.assertEqual((2,1,True),(c['x4'],c['opposite'],c['known_discontinuity']))
    def test_reference_change(self):
        for j in range(4):
            p=[code(j+i) for i in range(5)]
            a=decode(p); b=decode([x[::-1] for x in p])
            self.assertEqual((1,2,4),(a['x1_A_rise'],a['x2_A'],a['x4']))
            self.assertEqual((-1,-2,-4),(b['x1_A_rise'],b['x2_A'],b['x4']))
