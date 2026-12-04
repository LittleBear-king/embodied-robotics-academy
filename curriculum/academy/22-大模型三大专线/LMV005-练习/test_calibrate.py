from unittest import TestCase,main
from calibrate import *
class T(TestCase):
    def test_base(self):
        p=report(load())
        self.assertEqual((p['slope'],p['offset_ms'],p['fit_range_ms']),('501/500','35',[0,2000]))
        self.assertEqual([r['residual_ms'] for r in p['fit_rows']],['0']*3)
        self.assertEqual([r['residual_ms'] for r in p['check_rows']],['0','3','0'])
        self.assertEqual([r['inside_fit_range'] for r in p['check_rows']],[True,True,False])
    def test_centering(self):
        fitrows=load()['fit']; a,b,_=fit(fitrows)
        c,d,_=fit([(n,x+10000,y) for n,x,y in fitrows])
        self.assertEqual((a,b),(c,d+c*10000))
    def test_no_spread(self):
        with self.assertRaisesRegex(ValueError,'spread'): fit([('a',3,4),('b',3,5)])
    def test_backwards(self):
        with self.assertRaisesRegex(ValueError,'oriented'): fit([('a',1,4),('b',2,3)])
    def test_duplicate(self):
        with self.assertRaises(ValueError): fit([('a',1,4),('a',2,5)])
    def test_bool(self):
        with self.assertRaises(ValueError): fit([('a',True,4),('b',2,5)])
    def test_disturbed(self):
        m=fit([('a',0,0),('b',1,4),('c',2,4)])
        self.assertEqual(m[:2],(F(2),F(2,3)))
        self.assertEqual(sum(F(r['residual_ms']) for r in evaluate(m,[('a',0,0),('b',1,4),('c',2,4)])),0)
if __name__=="__main__": main()
