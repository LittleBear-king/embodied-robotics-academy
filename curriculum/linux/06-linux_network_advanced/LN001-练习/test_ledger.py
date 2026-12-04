import unittest
from fractions import Fraction as F
from ledger import ledger, profile

class Audit(unittest.TestCase):
    def test_independent_vectors(self):
        self.assertEqual([tuple(ledger(i).values()) for i in (0,18,19,100,1472)],
            [(0,28,18,64,84),(18,46,0,64,84),(19,47,0,65,85),
             (100,128,0,146,166),(1472,1500,0,1518,1538)])
    def test_rates(self):
        p=profile([1472],100_000_000)
        self.assertEqual(p['goodput'],F(1472*100_000_000,1538))
        self.assertEqual(profile([0])['pps'],F(1_000_000_000,672))
    def test_window(self):
        p=profile([0]*10)
        self.assertEqual(p['burst_s'],F(6624,10**9))
        self.assertEqual(p['cycle_s']-p['burst_s'],F(96,10**9))
    def test_mix(self):
        a=profile([18,1472])
        self.assertEqual(a['pps'], F(2*10**9,12976))
        self.assertEqual(a['goodput'],F(1490*10**9,1622))
        self.assertEqual(profile([18,1472]*20)['pps'],a['pps'])
    def test_invariants(self):
        for i in range(1473):
            r=ledger(i)
            self.assertEqual(r['ip']+r['pad']+18,r['mac'])
            self.assertLessEqual(profile([i])['goodput'],10**9)
    def test_errors(self):
        for i in [-1,1473,True,1.5,None]:
            with self.assertRaises(ValueError): ledger(i)
        for lengths,rate in [([],10),([0],0),([0],-1),([0],True)]:
            with self.assertRaises(ValueError): profile(lengths,rate)

if __name__=="__main__": unittest.main()
