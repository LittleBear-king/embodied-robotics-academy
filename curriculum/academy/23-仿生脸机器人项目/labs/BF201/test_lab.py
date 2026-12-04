import unittest
from lab import *
class Test(unittest.TestCase):
    def test_matches(self):
        self.assertEqual(run()['signed_ms'],[0]*4)
        self.assertEqual(run(40)['signed_ms'],[40]*4)
    def test_deadband(self):
        self.assertEqual(edges([(0,.6),(10,.1),(20,.20),(30,.24),(40,.30)]),[(10,'close'),(40,'open')])
    def test_missing(self):
        self.assertEqual(score([(10,'close')],[])['miss'],1)
    def test_extra(self):
        self.assertEqual(score([],[(10,'close')])['extra'],1)
    def test_invalid(self):
        with self.assertRaises(ValueError): validate([Interval(10,20,"a"),Interval(19,25,"m")])
    def test_assignment(self):
        a=score([(10,'close'),(90,'close')],[(80,'close')])
        self.assertEqual(a['signed_ms'],[-10])
if __name__=='__main__': unittest.main()
