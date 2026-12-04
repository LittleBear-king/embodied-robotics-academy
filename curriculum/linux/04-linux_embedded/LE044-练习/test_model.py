from itertools import product
import unittest
from model import DEFAULT, assess, report

class ModelTests(unittest.TestCase):
    def test_cards(self):
        self.assertEqual(report(),dict(baseline=("sampling",1,"low"),uncovered=("unknown",None,None),
            latch=("logical",1,None),unknown_polarity=("logical",1,None),
            wrong_generation=("reject",None,None),released=("reject",None,None),
            read_error=("reject",None,None),first=("sampling",0,"low")))
    def test_coverage_oracle(self):
        membership = [set(),{7},{2},{7,2},{9},{7,9},{2,9},{7,2,9}]
        truth = {(True,True):"low",(True,False):"high",(False,True):"high",(False,False):"low"}
        for mask,bits,target,path,pol in product(range(8),range(8),(7,2,9),("sample","latch",None),
                                                    (True,False,None)):
            active = target in membership[bits]
            category = ("unknown",None,None)
            if target in membership[mask]:
                category = ("logical",active,None)
                if path=="sample" and pol is not None:
                    category = ("sampling",active,truth[active,pol])
            self.assertEqual(assess(DEFAULT | dict(mask=mask,bits=bits,offset=target,path=path,low=pol)),
                             category)
    def test_interval(self):
        valid = {10,11,12,13,14,15,16,17,18,19}
        for time in range(5,25):
            self.assertEqual(assess(DEFAULT | dict(time=time))[0],"sampling" if time in valid else "reject")
    def test_foreign_identity(self):
        for patch in (dict(chip="B"),dict(epoch=2),dict(generation=2),dict(mask=8),dict(offset=0)):
            self.assertEqual(assess(DEFAULT | patch),("reject",None,None))
    def test_contradiction_before_unknown(self):
        self.assertEqual(assess(DEFAULT | dict(chip=None,ok=False)),("reject",None,None))
        self.assertEqual(assess(DEFAULT | dict(epoch=None)),("unknown",None,None))
    def test_zero_is_not_absent(self):
        self.assertEqual(assess(DEFAULT | dict(bits=0)),("sampling",0,"high"))
        self.assertEqual(assess(DEFAULT | dict(bits=None)),("unknown",None,None))
