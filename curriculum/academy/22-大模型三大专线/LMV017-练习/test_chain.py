from unittest import TestCase,main
from chain import *
class Case(TestCase):
    def test_independent_anchors(self):
        r=report()
        self.assertEqual(r["fixture"],('fixture',(7,2,10)))
        self.assertEqual(r["base"],('base',(28,27,20)))
        self.assertEqual(r["tool_origin_base"],(24,25,17))
    def test_inverse_chain(self):
        x,y,p=load(); z=x.after(y)
        self.assertEqual(y.inv().after(x.inv()),z.inv())
        self.assertEqual(z.inv().at(*z.at('tool',p)),('tool',p))
    def test_bad_order(self):
        x,y,p=load()
        with self.assertRaisesRegex(ValueError,'chain'):y.after(x)
    def test_wrong_point_frame(self):
        x,y,p=load()
        with self.assertRaisesRegex(ValueError,'frame'):x.at('tool',p)
    def test_unrotated_fails(self):self.assertEqual(report()['wrong_unrotated_sum'],(39,28,20))
    def test_chain_rotation(self):
        r=report()["compound_rows"]
        self.assertEqual((mv(r,(1,0,0)),mv(r,(0,1,0)),mv(r,(0,0,1))),((0,1,0),(0,0,1),(1,0,0)))
    def test_no_reflection(self):
        with self.assertRaisesRegex(ValueError,'rotation'): T('a','b',((1,0,0),(0,1,0),(0,0,-1)),(0,0,0))
if __name__=='__main__':main()
