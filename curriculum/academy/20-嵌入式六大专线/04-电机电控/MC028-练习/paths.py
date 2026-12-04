"""Pure symbolic graph. No device, port, network, or time I/O."""
from itertools import product
import unittest


def reach(edges, source, target):
    seen = {source}
    todo = [source]
    while todo:
        u = todo.pop()
        if u == target:
            return True
        for a, b in edges:
            if a == u and b not in seen:
                seen.add(b)
                todo.append(b)
    return False


def evaluate(raw, active_high, fast, notice, handler, final):
    evidence = raw, active_high, fast, notice, handler, final
    if any(v is not None and type(v) is not bool for v in evidence):
        raise ValueError("ternary evidence")
    choices = [(False, True) if v is None else (v,) for v in evidence]
    out = set()
    for level, polarity, f, n, h, g in product(*choices):
        asserted = level == polarity
        edges = [(a,b) for a,b,enabled in (
            ("fault","gate",f), ("fault","notice",n),
            ("notice","gate",h), ("gate","drop",g),
            ("notice","log",True)) if enabled]
        out.add((asserted, asserted and reach(edges,"fault","log"),
                 asserted and reach(edges,"fault","drop")))
    return frozenset(out)


class Lab(unittest.TestCase):
    def test_gold(self):
        self.assertEqual(evaluate(False, False, True, False, False, True), {(True,False,True)})
        self.assertEqual(evaluate(True, False, True, False, False, True), {(False,False,False)})
        self.assertEqual(evaluate(False, False, False, True, False, True), {(True,True,False)})
        self.assertEqual(evaluate(False, False, True, True, True, False), {(True,True,False)})
        self.assertEqual(evaluate(False, False, True, True, False, True), {(True,True,True)})
        self.assertEqual(evaluate(True, True, False, True, True, True), {(True,True,True)})
        self.assertEqual(evaluate(False, True, True, True, True, True), {(False,False,False)})

    def test_unknown(self):
        self.assertEqual(evaluate(False, False, None, False, False, True),
                         {(True,False,False),(True,False,True)})
        self.assertEqual(evaluate(False, None, True, True, True, True),
                         {(False,False,False),(True,True,True)})
        self.assertEqual(evaluate(None, False, True, True, True, False),
                         {(False,False,False),(True,True,False)})
        self.assertTrue(reach([("a","b"),("b","a"),("b","c")],"a","c"))
        self.assertFalse(reach([("a","b"),("b","a")],"a","c"))
        with self.assertRaises(ValueError):
            evaluate(0,False,True,True,True,True)

    def test_minimal_routes_oracle(self):
        n = 0
        for case in product((False, True, None), repeat=6):
            reference = set()
            for full in product((False, True), repeat=6):
                if any(x is not None and x != y for x,y in zip(case,full)):
                    continue
                level, high, fast, notify, handler, gate = full
                fault = level if high else not level
                reference.add((fault, fault and notify,
                               fault and ((fast and gate) or (notify and handler and gate))))
            self.assertEqual(evaluate(*case), reference)
            n += 1
        self.assertEqual(n,729)


if __name__ == "__main__":
    unittest.main()
