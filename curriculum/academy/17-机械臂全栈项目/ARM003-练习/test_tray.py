import unittest
from tray import example,measure
class TestTray(unittest.TestCase):
    def test_nominal(self):
        r=measure(example(shift=(124,-52)))
        self.assertEqual((r['verdict'], r['pitch'],r['closure']),('PASS',(12,10),0))
    def test_warp(self):
        r=measure(example(.50))
        self.assertEqual(r['verdict'],'FAIL')
        self.assertEqual(r['closure'],0)
    def test_guard(self): self.assertEqual(measure(example(.26))['verdict'],'REVIEW')
    def test_missing(self):
        t=example();del t['points'][1,1]
        with self.assertRaises(ValueError): measure(t)
    def test_subset(self):
        t=example();del t['points'][2,1]
        self.assertEqual(measure(t)['verdict'],'SAMPLED')
    def test_units_and_revision(self):
        for k,v in [('unit','m'),('rev','B')]:
            t=example();t[k]=v
            with self.assertRaises(ValueError):measure(t)
    def test_datum(self):
        for c in [0,1]:
            t=example()
            if c:t['datum'][1]=t['datum'][0]
            else:t['datum'][2]=(60,5)
            with self.assertRaises(ValueError):measure(t)
    def test_bad_number(self):
        t=example();t['points'][2,1]=(float('nan'),2)
        with self.assertRaises(ValueError):measure(t)
if __name__=='__main__':unittest.main()
