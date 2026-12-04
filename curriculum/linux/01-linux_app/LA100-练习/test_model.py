from hashlib import sha256
import itertools
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from model import load, manifest, review, stage


class CapstoneTests(unittest.TestCase):
    def test_clean_rooms(self):
        d = load()
        r,t = d["receipt"], d["trace"]
        ref = {
            "receipt.json": sha256(b'{"limit":5,"round":7,"target":"paper-only"}\n').hexdigest(),
            "trace.json": sha256(b'{"attempts":[["a",4],["a",4]],"charges":[2,2,1],"intent":4,"open":["target-run","recovery"],"queue":["a","b"],"released":["a","b"],"round":7}\n').hexdigest(),
        }
        names = []
        for patch, expected in zip(d["modes"].values(), [
            ("paper-capstone",{"used":5,"effects":1,"open":["target-run","recovery"]}),
            ("digest",["trace.json"]),
        ]):
            with TemporaryDirectory(prefix="la100-test-") as fresh:
                directory = Path(fresh)
                self.assertFalse(list(directory.iterdir()))
                stage(directory,r,dict(t, **patch))
                names.append(sorted(p.name for p in directory.iterdir()))
                self.assertEqual(review(directory,ref),expected)
            self.assertFalse(directory.exists())
        self.assertEqual(names[0],names[1])

    def test_composed_paper_gates(self):
        d = load()
        keys = ["round","charges","released","attempts","open"]
        bad = [6,[2,3,1],["a","a"],[["a",4],["a",5]],["target-run"]]
        verdicts = ["identity","budget","ledger","intent","open-items"]
        with TemporaryDirectory(prefix="la100-gates-") as fresh:
            root = Path(fresh)
            for states in itertools.product((False,True), repeat=5):
                t = dict(d["trace"], **{k:v for k,v,s in zip(keys,bad,states) if s})
                stage(root,d["receipt"],t)
                actual,_ = review(root,manifest(d["receipt"],t))
                first = next((name for name, s in zip(verdicts,states) if s), "paper-capstone")
                self.assertEqual(actual,first)

    def test_inventory_first(self):
        d = load()
        with TemporaryDirectory(prefix="la100-inventory-") as fresh:
            root = Path(fresh)
            ref = manifest(d["receipt"],d["trace"])
            stage(root,d["receipt"],d["trace"])
            root.joinpath("other.txt").write_text("only paper",encoding="ascii")
            self.assertEqual(review(root,ref),("inventory",None))
            root.joinpath("other.txt").unlink()
            root.joinpath("trace.json").unlink()
            self.assertEqual(review(root,ref),("inventory",None))
