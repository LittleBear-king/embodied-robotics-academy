from unittest import TestCase,main
from encoding import *
class T(TestCase):
    def test_base(self): self.assertEqual([r['turn'] for r in inspect(load())],['1/10','0','1/20','1/40'])
    def test_zero(self): self.assertEqual(decode(100,load()['profiles']['left-a']),0)
    def test_sign(self): self.assertEqual(decode(180,load()['profiles']['right-a']),F(-1,10))
    def test_tie(self): self.assertEqual(decode(300,load()['profiles']['left-a']),F(-1,2))
    def test_wrap(self): self.assertEqual(decode(390,load()['profiles']['left-a']),F(-11,40))
    def test_wrong_joint(self):
        d=load();d['cases'][0]['joint']='right'
        with self.assertRaises(ValueError):inspect(d)
    def test_bad_value(self):
        for x in (-1,400,True):
            with self.assertRaises(ValueError):decode(x,load()['profiles']['left-a'])
    def test_unknown_id(self):
        d=load();d['cases'][0]['profile']='missing'
        with self.assertRaises(ValueError):inspect(d)
if __name__=='__main__': main()
