import unittest
from boundary import *
class Boundary(unittest.TestCase):
    p=Plan('fixture','memory',('model','inspect'),'stop')
    def test_good(self): self.assertEqual(simulate(self.p,2),('synthetic',('tick-0','tick-1')))
    def test_unknown_step(self): self.assertEqual(audit(Plan('fixture','memory',('unknown',),'stop')),('operation',))
    def test_endpoints(self): self.assertEqual(audit(Plan('live','driver',('model',),'stop')),('source','sink'))
    def test_no_fallback(self): self.assertEqual(audit(Plan('fixture','memory',('model',),'live')),('fallback',))
    def test_no_partial_result(self): self.assertEqual(simulate(Plan('fixture','memory',('model','live'),'stop'),2),('rejected',()))
    def test_empty(self): self.assertEqual(audit(Plan('fixture','memory',(),'stop')),('empty',))
if __name__=='__main__': unittest.main()
