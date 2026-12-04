import unittest
from overlap import Claim, review

def C(agent, role, lo=0, hi=5, net='N', scenario='s'):
    return Claim(net,agent,role,lo,hi,scenario)
class Overlap(unittest.TestCase):
    def test_overlap(self):
        self.assertEqual(review([C('A','drive',1,4),C('B','drive',3,6)]),
                         [('s','N',3,4,'drive-contention')])
    def test_touching(self):
        self.assertEqual(review([C('A','drive',1,3),C('B','drive',3,6)]),[])
    def test_domains(self):
        self.assertEqual(review([C('A','drive'),C('B','drive',scenario='u'),C('C','drive',net='P')]),[])
    def test_high_impedance_not_asserted(self):
        self.assertEqual(review([C('A','listen'),C('B','unresolved')])[0][-1],'missing-evidence')
    def test_bias(self):
        self.assertEqual(review([C('A','listen'),C('B','bias')])[0][-1],'loading-review')
    def test_invalid(self):
        with self.assertRaises(ValueError): review([C('A','drive',3,3)])
if __name__=='__main__': unittest.main()
