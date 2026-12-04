import unittest
from window import F,window,assess
class Windows(unittest.TestCase):
    r=('.2','2.8')
    def test_uni(self): self.assertEqual(window('unidirectional',self.r,'.2','.2'),(0,13))
    def test_mid(self): self.assertEqual(window('bidirectional',self.r,'1.5','.2'),(F(-13,2),F(13,2)))
    def test_unequal(self): self.assertEqual(window('bidirectional',self.r,'1.1','.2'),(F(-9,2),F(17,2)))
    def test_negative_contract(self): self.assertEqual(assess('unidirectional',self.r,'1.1','.2',-1),'outside-contract')
    def test_boundary(self):
        self.assertEqual(assess('bidirectional',self.r,'1.5','.2','6.5'),'within-model')
        self.assertEqual(assess('bidirectional',self.r,'1.5','.2','6.6'),'outside-range')
    def test_bad(self):
        for mode,z,s in [('unknown','1.1','.2'),('bidirectional','3','.2'),('bidirectional','1.1','0')]:
            with self.assertRaises(ValueError): window(mode,self.r,z,s)
if __name__=='__main__': unittest.main()
