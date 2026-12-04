from dataclasses import replace
from itertools import permutations,product
import unittest
from restart import Witness, validate

def w(phase, stamp, result="ok", **fields):
    base=dict(unit="duck-paper", attempt="retry", parent="first",
              config="classroom-v1", phase=phase, stamp=stamp, result=result)
    return Witness(**(base|fields))

def check(rows,mark=4):
    return validate(mark,rows)

FULL=(w("recovered",5),w("identity",6),w("config",7),w("function",8))

class Paper(unittest.TestCase):
    def test_partial(self):
        for bits in product((False,True),repeat=4):
            rows=[r for r,take in zip(FULL,bits) if take]
            self.assertEqual(check(rows),"review" if all(bits) else "pending")

    def test_cutover_and_order(self):
        for stamp in range(10):
            expected = "review" if stamp > 5 else "pending"
            self.assertEqual(check((*FULL[:3],w("function",stamp))),expected)
        for rows in permutations(FULL * 2):
            self.assertEqual(check(rows),"review")

    def test_failure_after_recovery_only(self):
        self.assertEqual(check((FULL[0],w("config",7,"bad"))),"failed")
        self.assertEqual(check((FULL[0],w("config",4,"bad"))),"pending")
        self.assertEqual(check((w("config",7,"bad"),)),"pending")
        self.assertEqual(check((w("recovered",5,"bad"),)),"failed")

    def test_wrong_scope(self):
        for field,value in (("unit","neighbor"),("attempt","first"),
                            ("parent","unknown"),("config","other")):
            foreign=replace(FULL[3],**{field:value})
            self.assertEqual(check((*FULL[:3],foreign)),"pending")

    def test_malformed_and_conflicts(self):
        self.assertEqual(check((*FULL,w("function",9))),"invalid")
        self.assertEqual(check((*FULL,w("function",3))),"review")
        self.assertEqual(check((*FULL,w("unfrozen",9))),"invalid")
        self.assertEqual(check(FULL,True),"invalid")
