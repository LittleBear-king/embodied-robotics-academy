import itertools
import unittest
from model import load, review


class HandoffTests(unittest.TestCase):
    def test_fixed(self):
        d = load()
        for patch, expected in zip(d["modes"].values(), [
            ("paper-handoff-with-open",["identity","offline-replay"],[],[]),
            ("reject",[],["identity","offline-replay"],[]),
        ]):
            rows = dict(d, **patch)
            self.assertEqual((len(rows["required"]),len(rows["open"])), (2,2))
            self.assertEqual(review(d["contract"], d["evidence"], rows["required"], rows["open"]), expected)

    def test_independent_state_matrix(self):
        d = load()
        c = d["contract"]
        for states in itertools.product(range(4), repeat=4):
            required, pending, passed, wrong, gaps = [], [], [], [], []
            for i, (key, mode) in enumerate(zip(c["required"] + c["deferred"], states)):
                if i < 2:
                    if mode == 0:
                        required.append(d["required"][i])
                        passed.append(key)
                    elif mode == 1:
                        required.append([key,"unknown"])
                        gaps.append(key)
                    elif mode == 2:
                        required.append([key,d["required"][1-i][1]])
                        wrong.append(key)
                    else:
                        pending.append([key,"owner","window","criterion"])
                        wrong.append(key)
                else:
                    if mode == 0:
                        pending.append(d["open"][i-2])
                    elif mode == 1:
                        gaps.append(key)
                    elif mode == 2:
                        pending.append([key,None,"window","criterion"])
                        gaps.append(key)
                    else:
                        required.append([key,"proof-a"])
                        wrong.append(key)
            expected = ("reject" if wrong else "hold" if gaps else "paper-handoff-with-open", passed, wrong, gaps)
            self.assertEqual(review(c,d["evidence"],required,pending), expected)

    def test_binding_and_scope(self):
        d = load()
        c, e, p, o = (d[k] for k in ("contract","evidence","required","open"))
        for change in ([["proof-a",8,"paper-r9","identity"],e[1]], [["proof-a",9,"other","identity"],e[1]]):
            self.assertEqual(review(c,change,p,o), ("reject",["offline-replay"],["identity"],[]))
        for args in ((e+e[:1],p,o),(e,p+p[:1],o),(e,p,o+[["other","owner","window","proof"]])):
            self.assertEqual(review(c,*args)[0], "bad-scope")
