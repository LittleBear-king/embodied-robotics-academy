from itertools import product
import unittest
from model import load,examples,verify


class Checks(unittest.TestCase):
    def test_fixed(self):
        for f,c in examples():
            with self.subTest(case=f["name"]):
                r=verify(c)
                self.assertEqual(r["failed"],f["expect"])
                self.assertEqual(r["effects"],0)

    def test_independent_failure_combinations(self):
        raw=load()
        vectors=[
          ("after","bound",["paper",9],"volume"),
          ("before","evidence",None,"write"),
          ("after","evidence",None,"read"),
          ("after","owner",None,"ownership"),
          ("after","protected",[],"retained"),
          ("after","path",None,"path"),
          ("after","old_visible",True,"old_unbound"),
        ]
        for bits in product((False,True),repeat=len(vectors)):
            case={side:data.copy() for side,data in raw["base"].items()}
            expected=[]
            for bit,(side,key,val,gate) in zip(bits,vectors):
                if bit:
                    case[side][key]=val
                    expected.append(gate)
            r=verify(case)
            self.assertEqual(r["failed"],expected)
            self.assertEqual(r["status"],"not-verified" if expected else "verified")
            self.assertEqual(r["effects"],0)

    def test_path_cannot_substitute_for_data(self):
        data=dict(examples().__iter__().__next__()[1])
        data["after"]={**data["after"],"evidence":["t2",["paper",8],"read","mark-8",False]}
        r=verify(data)
        self.assertTrue(r["evidence"]["path"])
        self.assertEqual(r["failed"],["read"])


if __name__=="__main__":
    unittest.main()
