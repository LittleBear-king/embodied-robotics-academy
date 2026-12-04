import unittest
from gate import Fact,gate
class BoardGate(unittest.TestCase):
    def g(self,*facts): return gate({'x':'measurement'},facts,'r1','cold')
    def f(self,kind='measurement',rev='r1',scenario='cold',valid=True):
        return Fact('x',kind,rev,scenario,valid)
    def test_nominal(self): self.assertEqual(self.g(self.f()),(True,{'x':'supported'}))
    def test_drawing_not_measurement(self): self.assertEqual(self.g(self.f(kind='drawing')),(False,{'x':'missing'}))
    def test_variant(self): self.assertEqual(self.g(self.f(rev='r2'),self.f(scenario='warm')),(False,{'x':'missing'}))
    def test_conflict(self): self.assertEqual(self.g(self.f(),self.f(valid=False)),(False,{'x':'conflict'}))
    def test_negative(self): self.assertEqual(self.g(self.f(valid=False)),(False,{'x':'failed'}))
    def test_empty(self): self.assertEqual(gate({},(),'r1','cold'),(False,{}))
if __name__=='__main__': unittest.main()
