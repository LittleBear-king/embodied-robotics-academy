import hashlib
import itertools
import unittest
from model import load, make, review


class BuildReceiptTests(unittest.TestCase):
    def test_fixed(self):
        d = load()
        canonical = b'{"epoch":40,"payload":{"unit":"paper-count","value":4},"schema":"rb-v1","target":"paper64"}\n'
        self.assertEqual(make(d["recipe"], d["runs"][0], "frozen-inputs"), canonical)
        expected = hashlib.sha256(canonical).hexdigest()
        a, b = (review(d["recipe"], *d["runs"], mode) for mode in d["modes"])
        self.assertEqual(a, {"bytes_equal":True,"same_contract_projection":True,"sha256":[expected,expected]})
        self.assertEqual((b["bytes_equal"],b["same_contract_projection"]), (False,True))
        self.assertNotEqual(*b["sha256"])

    def test_independent_bytes_grid(self):
        d = load()
        for target, value, epoch, w1, w2, t1, t2, mode in itertools.product(
            ("paper32","paper64"), (0,4,9), (0,40), ("a","b"), ("a","b"), (1,2), (1,2), d["modes"]
        ):
            recipe = dict(d["recipe"], target=target, epoch=epoch, payload={"value":value,"unit":"paper-count"})
            expected = '{"epoch":%d,"payload":{"unit":"paper-count","value":%d},"schema":"rb-v1","target":"%s"' % (epoch,value,target)
            texts = []
            for w,t in ((w1,t1), (w2,t2)):
                run = {"workspace":w, "clock":t}
                want = (('{"clock":%d,' % t + expected[1:] + ',"workspace":"%s"' % w) if mode == "provenance-in-body" else expected) + '}\n'
                texts.append(want.encode("ascii"))
                self.assertEqual(make(recipe, run, mode), texts[-1])
            self.assertEqual(texts[0] == texts[1], mode == "frozen-inputs" or (w1,t1)==(w2,t2))

    def test_boundaries(self):
        d = load()
        first = d["runs"][0]
        recipe = d["recipe"]
        baseline = make(recipe, first, "frozen-inputs")
        for change in ({"target":"paper32"}, {"epoch":41}, {"payload":{"unit":"paper-count","value":5}}):
            self.assertNotEqual(make(dict(recipe, **change), first, "frozen-inputs"), baseline)
        self.assertEqual(make(dict(reversed(list(recipe.items()))), first, "frozen-inputs"), baseline)
