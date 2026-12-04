from unittest import TestCase,main
from target import *
class T(TestCase):
    def test_all_four(self):
        w,h,c=load()
        for swap in (False,True):
            for mirror in (False,True):
                self.assertEqual(diagnose(pack(transform(c,swap,mirror)),w,h,c),
                                 [{"order":"BGR" if swap else "RGB","mirrored":mirror}])
    def test_anchor_after_both(self):
        _,_,c=load()
        self.assertEqual(transform(c,True,True)[0][-1],(5,13,250))
    def test_symmetry_ambiguous(self):
        row=(((1,1,1),(1,1,1)),)
        self.assertEqual(len(diagnose(pack(row),2,1,row)),4)
    def test_bad_length(self):
        w,h,c=load()
        with self.assertRaises(ValueError): diagnose(pack(c)[:-1],w,h,c)
    def test_bad_value(self):
        w,h,c=load();d=pack(c);d[0]=True
        with self.assertRaises(ValueError): diagnose(d,w,h,c)
    def test_unsupported(self):
        w,h,c=load()
        self.assertEqual(diagnose(pack(c[::-1]),w,h,c),[])
    def test_no_collision(self):
        _,_,c=load()
        self.assertEqual(len({tuple(pack(transform(c,b,m))) for b in (True,False) for m in (True,False)}),4)
if __name__=="__main__":main()
