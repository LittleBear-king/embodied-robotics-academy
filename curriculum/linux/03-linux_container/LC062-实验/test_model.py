from itertools import product,permutations
import unittest
from model import classify,examples,load


class Checks(unittest.TestCase):
    def test_fixed(self):
        for c,rows in examples():
            with self.subTest(case=c["name"]):
                out=classify(rows,c.get("source","A"),c.get("vlan",10))
                self.assertEqual([out[k] for k in ("ingress","forward","unknown")],c["expect"])

    def test_order(self):
        for order in permutations(load()["base"]):
            self.assertEqual(classify(order,"A",10)["forward"],["B"])

    def test_gate_grid(self):
        for match, v, state, allow in product((False,True),(False,True),
                ("forward","blocked","unknown"),("allow","deny","unknown")):
            out=classify([["a","X",[1],"forward","allow"],
                   ["b","X" if match else "Y",[1] if v else [2],state,allow]],"a",1)
            self.assertEqual(bool(out["forward"]),match and v and state=="forward" and allow=="allow")
            self.assertEqual(bool(out["unknown"]),match and v and state!="blocked"
                             and allow!="deny" and "unknown" in (state,allow))

    def test_duplicate(self):
        rows=load()["base"]
        with self.assertRaises(ValueError):
            classify(rows+rows[:1],"A",10)


if __name__=="__main__":
    unittest.main()
