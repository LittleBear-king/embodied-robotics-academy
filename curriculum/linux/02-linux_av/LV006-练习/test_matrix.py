import unittest
from matrix import SAMPLES,forward,inverse,encode,decode,table
class Tests(unittest.TestCase):
    def test_red_matrix_independent_reference(self):
        self.assertEqual(encode(forward((1,0,0),'601'),'limited'),(81,90,240))
        self.assertEqual(encode(forward((1,0,0),'709'),'limited'),(63,102,240))
    def test_neutral(self):
        for k in ('601','709'):
            for s,y in [('black',16),('white',235),('gray',126)]:
                self.assertEqual(encode(forward(SAMPLES[s],k),'limited'),(y,128,128))
    def test_blue(self):
        self.assertEqual(encode(forward((0,0,1),'709'),'limited'),(32,240,118))
    def test_float_inverse(self):
        for rgb in SAMPLES.values():
            for m in ('601','709'):
                for a,b in zip(rgb,inverse(forward(rgb,m),m)): self.assertAlmostEqual(a,b)
    def test_range_is_independent(self):
        self.assertEqual(decode((16,128,128),'limited'),(0,0,0))
        self.assertEqual(decode((16,128,128),'full-demo'),(16/255,0,0))
    def test_mismatched_matrix(self):
        self.assertGreater(abs(inverse(forward((1,0,0),'601'),'709')[0]-1),0.05)
    def test_quantized_not_exact(self):
        rgb=SAMPLES['skin-label']
        recover=inverse(decode(encode(forward(rgb,'709'),'limited'),'limited'),'709')
        self.assertNotEqual(rgb,recover)
        self.assertLess(max(abs(a-b) for a,b in zip(rgb,recover)),.007)
    def test_table(self): self.assertEqual(len(list(table())),25)
if __name__=='__main__':unittest.main()
