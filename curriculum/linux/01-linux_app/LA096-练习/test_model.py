import itertools
import unittest
from model import load, submit


class IdempotenceTests(unittest.TestCase):
    def test_fixed(self):
        d = load()
        for value, expected in zip(d["modes"].values(), ("replayed","conflict")):
            ledger, c, base = {}, d["contract"], d["first"]
            status, first = submit(c, ledger, base)
            self.assertEqual(status, "committed")
            state, second = submit(c, ledger, dict(base, value=value, link=d["retry_link"]))
            self.assertEqual((state, second, len(ledger)), (expected, first if expected=="replayed" else None, 1))

    def test_matrix(self):
        d = load()
        base, c = d["first"], d["contract"]
        variants = tuple(itertools.product(("k1","k2"), (0,4,9)))
        for attempts in itertools.product(variants, repeat=4):
            ledger = {}
            for i,(key,value) in enumerate(attempts):
                past = [v for k,v in attempts[:i] if k == key]
                wanted = "committed" if not past else "replayed" if past[0] == value else "conflict"
                state, result = submit(c, ledger, dict(base, key=key, value=value, link=f"paper-{i}"))
                self.assertEqual((state, result), (wanted, None if wanted == "conflict" else {"key":key,"generation":7,"value":value}))
                self.assertEqual(len(ledger), len({k for k,_ in attempts[:i+1]}))

    def test_rejections_and_copy(self):
        d = load()
        c, ledger, base = d["contract"], {}, d["first"]
        for patch, why in [
            ({"generation":6}, "wrong-scope"), ({"scope":"other"}, "wrong-scope"),
            ({"verb":"other"}, "wrong-verb"), ({"value":True}, "wrong-value"),
            ({"value":None}, "wrong-value"), ({"value":10}, "wrong-value"),
        ]:
            self.assertEqual(submit(c, ledger, dict(base, **patch)), (why,None))
            self.assertEqual(len(ledger), 0)
        first = submit(c, ledger, base)[1]
        first["value"] = 9
        self.assertEqual(submit(c, ledger, base)[1]["value"], 4)
