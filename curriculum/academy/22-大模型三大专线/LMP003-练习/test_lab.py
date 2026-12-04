import unittest
from lab import compare,cases,stats
class Test(unittest.TestCase):
    def test_regular(self):
        self.assertEqual(cases()['regular']['production']['gaps'],[12]*5)
        self.assertEqual(cases()['regular']['delays'],[3]*6)
    def test_buffered(self):
        r=cases()['buffered']
        self.assertEqual(r['chunk']['gaps'],[36])
        self.assertEqual(r['assigned_receipt']['gaps'],[0,0,36,0,0])
    def test_identifiability(self):
        a,b=(cases()[k] for k in ('buffered','ambiguous'))
        self.assertEqual(a['chunk'],b['chunk'])
        self.assertEqual(a['assigned_receipt'],b['assigned_receipt'])
        self.assertNotEqual(a['production'],b['production'])
    def test_short(self):
        for k in ('empty','one'):
            self.assertIsNone(cases()[k]['production']['mean'])
            self.assertIsNone(cases()[k]['production']['p95'])
    def test_invalid(self):
        for ts,cs in (([2,1],[]),([1,2],[(3,[1,1])]),([5],[(3,[1])]),
                      ([1,2],[(3,[1]),(2,[2])]),([1],[(2,[])])):
            with self.assertRaises(ValueError): compare(ts,cs)
    def test_quantile_rank(self):
        self.assertEqual(stats(list(range(20))+[100])['p95'],1)
        self.assertEqual(stats(list(range(20))+[100])['max'],81)
    def test_simultaneous(self):
        self.assertEqual(compare([1,1],[(2,[1,2])])['production']['gaps'],[0])
