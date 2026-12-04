from itertools import product
import unittest
from review import review

class TestReview(unittest.TestCase):
    def test_independent_level_grid(self):
        process={(False,False):'low',(False,True):'high',
                 (True,False):'high',(True,True):'low'}
        flip={'low':'high','high':'low',None:None}
        n=0
        for logical,active_low,inverter,od,pull,domain,target_low in product(
            (False,True),(False,True),(False,True),(False,True),
            (False,True),(False,True),(False,True)):
            controller=process[active_low,logical]
            mode='float' if controller=='high' and od else controller
            source=None if mode=='float' and not pull else controller
            receiver=(flip[source] if inverter else source) if domain else None
            desired='low' if target_low else 'high'
            actual=receiver==desired if receiver is not None else None
            expected='unproven' if actual is None else 'agrees' if actual is logical else 'contradiction'
            self.assertEqual(review(logical,active_low,inverter,od,pull,domain,target_low),
                             (mode,receiver,expected))
            n+=1
        self.assertEqual(n,128)

    def test_inverter_and_open_drain(self):
        self.assertEqual(review(True,False,True,False,False,True,True),
                         ('high','low','agrees'))
        self.assertEqual(review(True,True,True,False,False,True,True),
                         ('low','high','contradiction'))
        self.assertEqual(review(False,True,False,True,False,True,True),
                         ('float',None,'unproven'))
        self.assertEqual(review(False,True,False,True,True,True,True),
                         ('float','high','agrees'))

    def test_no_scope_and_no_domain(self):
        self.assertEqual(review(True,True,None,False,True,True,True),
                         ('low',None,'unproven'))
        self.assertEqual(review(True,True,False,False,True,False,True),
                         ('low',None,'unproven'))
        self.assertEqual(review(True,None,False,False,True,True,True),
                         (None,None,'unproven'))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            review(1,True,False,False,False,True,True)
