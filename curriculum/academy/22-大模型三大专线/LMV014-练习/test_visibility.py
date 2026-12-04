from unittest import TestCase,main
from visibility import *
class T(TestCase):
    def test_occlusion_differs(self):
        a,b=report().values()
        self.assertEqual((a['target']['status'],b['target']['status']),('occluded','visible'))
        self.assertEqual((a['target']['cell'],b['target']['cell']),((3,2),(1,2)))
    def test_half_open(self):
        a,b=report().values()
        self.assertEqual(a['near_boundary']['status'],'outside')
        self.assertEqual(b['near_boundary']['cell'],(4,2))
    def test_behind(self): self.assertTrue(all(r['behind']['status']=='behind' for r in report().values()))
    def test_ties(self): self.assertEqual([report()['A'][k]['status'] for k in ('front','tie')],['visible']*2)
    def test_order(self): self.assertEqual(audit(0,load()),audit(0,reversed(load())))
    def test_duplicate(self):
        with self.assertRaises(ValueError): audit(0,load()+load()[:1])
    def test_nonexact_ray(self):
        a=audit(0,[('near',0,0,3),('far',1,0,6)])
        self.assertEqual(a['far']['status'],'occluded')
if __name__=='__main__':main()
