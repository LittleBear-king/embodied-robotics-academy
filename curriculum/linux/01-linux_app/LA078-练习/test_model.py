import unittest
from itertools import product
from model import evaluate,fixture

class TestPaper(unittest.TestCase):
    def test_fixed(self):
        f=fixture()
        self.assertEqual(evaluate(f["policy"], f["modes"]["matched"]),"paper-accept")
        self.assertEqual(evaluate(f["policy"], f["modes"]["same-symbol-wrong-abi"]),"abi-block")
        with self.assertRaises(ValueError):
            evaluate(f["policy"],dict(f["modes"]["matched"],visible=1))

    def test_grid(self):
        f=fixture()
        p=f["policy"]
        keys=("visible","lookup","name","generation","version","size","convention","warm")
        good=(True,"found","entry","run-b",2,24,"paper-c",[7,14])
        bad=(False,"null","other","run-a",False,16,"other",[7,0])
        reasons=("object-unconfirmed","symbol-unconfirmed","symbol-unconfirmed","foreign-generation",
                 "abi-block","abi-block","abi-block","warm-block")
        for bits in product((False,True),repeat=8):
            r=dict(zip(keys,(b if i else g for i,g,b in zip(bits,good,bad))))
            expected=next((why for b,why in zip(bits,reasons) if b),"paper-accept")
            self.assertEqual(evaluate(p,r),expected)
        self.assertEqual(evaluate(p,dict(zip(keys,good)) | {"warm":[7,True]}),"warm-unconfirmed")
