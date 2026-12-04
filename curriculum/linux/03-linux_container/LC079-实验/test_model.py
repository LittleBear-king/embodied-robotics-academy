from itertools import product
import unittest

from model import evaluate, load

D=load()
S,C=D["sources"],D["commits"]

class Tests(unittest.TestCase):
    def test_fixed(self):
        expected = [
            ("mismatch",("g2","g1")), ("matched:commit_unproven","g2"),
            ("matched:committed","g2"), ("unknown:missing_capture",None),
            ("matched:committed","g2"),
        ]
        for capture,want in zip(D["captures"].values(),expected):
            self.assertEqual(evaluate(S,C,capture),want)
        self.assertEqual(evaluate(S,C,{"catalog":0,"objects":20}),("unknown:missing_image",None))
        self.assertEqual(evaluate(S,[[8,"g2"]],D["captures"]["committed"]),
                         ("conflict:commit_precedes_data","g2"))
        self.assertEqual(evaluate(S,[],D["captures"]["committed"]),("matched:commit_unproven","g2"))

    def test_reject(self):
        for changes in (
            (S,C,{"catalog":True}), (S,C,{"other":0}),
            (S,C+[[12,"new"]],{}), (S,C+[[26,"g2"]],{}),
            (dict(S,catalog=[[0,""]]),C,{})
        ):
            with self.assertRaises(ValueError):
                evaluate(*changes)

    def test_grid(self):
        a=[None]+["g0"]*4+["g1"]*5+["g2"]*5+["g3"]*6
        b=[None]+["g0"]*6+["g1"]*5+["g2"]*5+["g3"]*4
        first={"g0":1,"g1":8,"g2":13,"g3":18}
        for x,y in product(range(21),repeat=2):
            left,right=a[x],b[y]
            if None in (left,right):
                want=("unknown:missing_image",None)
            elif left!=right:
                want=("mismatch",(left,right))
            elif x>=first[left] and y>=first[left]:
                want=("matched:committed",left)
            else:
                want=("matched:commit_unproven",left)
            capture={"catalog":x,"objects":y}
            self.assertEqual(evaluate(S,C,capture),want)
            self.assertEqual(evaluate({k:v[::-1] for k,v in S.items()},C[::-1],capture),want)

if __name__=="__main__":
    unittest.main()
