import unittest
from budget import F,budget
class Budget(unittest.TestCase):
    def b(self): return budget((0,3),1,[('-.02','.02'),('-.01','.03')],'.2')
    def test_placement(self): self.assertEqual(self.b()['offset_fraction'],F(1,3))
    def test_excursion(self): self.assertEqual(self.b()['error_fraction'],F(1,60))
    def test_current(self): self.assertEqual(self.b()['error_current'],(F(-3,20),F(1,4)))
    def test_headroom(self): self.assertEqual(self.b()['headroom'],(F(97,100),F(39,20)))
    def test_zero_effect(self): self.assertEqual(budget((1,3),2,[],1)['error_fraction'],0)
    def test_bad(self):
        for z,c,s in [(0,[],1),(1,[(3,2)],1),(1,[],0)]:
            with self.assertRaises(ValueError): budget((0,3),z,c,s)
if __name__=='__main__': unittest.main()
