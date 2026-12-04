import unittest
from itertools import product
from model import evaluate,fixture

class TestLimits(unittest.TestCase):
    def test_fixed(self):
        f=fixture(); f.pop("modes")
        self.assertEqual(evaluate(**f,virtual_limit=64),("entry-rejected",32,40,16,0))
        self.assertEqual(evaluate(**f,virtual_limit=72),("touch-blocked",32,72,32,2))
        self.assertEqual(evaluate(**dict(f,touch=[0,0,1,1]),virtual_limit=72),("complete",32,72,32,2))
        self.assertEqual(evaluate(**dict(f,count=52),virtual_limit=72),("size-overflow",None,40,16,0))
        for bad in ([True],[4],[-1]):
            with self.assertRaises(ValueError):
                evaluate(**dict(f,touch=bad),virtual_limit=72)

    def test_grid(self):
        for count,width,page,ceiling,room,res in product(range(1,7),range(1,5),(1,2,3),(7,15,24),range(1,13),range(9)):
            raw=count*width
            blocks=next(x for x in range(page,raw+page,page) if x>=raw)//page
            refs=list(range(blocks))
            if raw>ceiling:
                want=("size-overflow",None,0,0,0)
            elif room<blocks*page:
                want=("entry-rejected",blocks*page,0,0,0)
            else:
                used=min(blocks,res//page)
                want=("complete" if used==blocks else "touch-blocked",blocks*page,blocks*page,used*page,used)
            self.assertEqual(evaluate(count,width,page,ceiling,0,0,res,refs,room),want)
