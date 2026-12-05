import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from itertools import product
from pathlib import Path

from model import run

TRUTH = ("pack","stage","try","health","commit")
ALLOWED = {TRUTH[:i] for i in range(6)}
FALL = {TRUTH[:i]+("fail",) for i in (3,4)}


def oracle(events, pack, fallback):
    candidates = [(len(events),5,"paper-prefix")]
    for pos in range(1,len(events)+1):
        prefix = events[:pos]
        if prefix == ("pack",) and pack != "K":
            candidates.append((pos,0,"package-rejected"))
        if prefix in FALL:
            candidates.append((pos,1,"paper-failure"))
        elif prefix not in ALLOWED:
            candidates.append((pos,2,"order-rejected"))
        elif prefix == TRUTH:
            candidates.append((pos,3,"paper-confirmed"))
    i,_,status = min(candidates)
    accepted = events[:i] if status in ("paper-prefix","paper-confirmed") else events[:i-1]
    trial = ("B" if "try" in accepted and status not in ("paper-failure","paper-confirmed") else None)
    proposal = ("A" if fallback=="qualified" else "isolate") if status=="paper-failure" else None
    return dict(status=status,examined=i,accepted=list(accepted),unused=len(events)-i,
                official="B" if status=="paper-confirmed" else "A",trial=trial,proposal=proposal,
                actual_update="not-run",permits_real_action=False)


class Demonstration(unittest.TestCase):
    def test_fixed(self):
        rows = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
        actual = [run(r) for r in rows]
        self.assertEqual([r["status"] for r in actual],[
            "paper-confirmed","package-rejected","paper-failure","paper-failure","paper-failure",
            "paper-prefix","order-rejected","paper-prefix"])
        self.assertEqual([r["official"] for r in actual],["B"]+["A"]*7)
        self.assertEqual([r["proposal"] for r in actual],[None,None,"A","isolate","isolate",None,None,None])
        self.assertEqual(actual[2]["unused"],1)
        self.assertEqual(actual[5]["trial"],"B")

    def test_independent_language_oracle(self):
        checked = 0
        for package,fallback in product(("K","J"),("qualified","unsafe","unknown")):
            for size in range(6):
                for word in product((*TRUTH,"fail"),repeat=size):
                    self.assertEqual(run(dict(package=package,fallback=fallback,events=list(word))),
                                     oracle(word,package,fallback))
                    checked += 1
        self.assertEqual(checked,55986)

    def test_clean_rooms(self):
        source = Path(__file__).resolve().parent
        results = []
        for flags in ("-IB","-IOB"):
            with tempfile.TemporaryDirectory(prefix="le099-clean-",dir=source) as temp:
                target = Path(temp)
                self.assertEqual(list(target.iterdir()),[])
                for name in ("model.py","cases.json"):
                    shutil.copyfile(source/name,target/name)
                output = subprocess.run([sys.executable,flags,"model.py"],cwd=target,check=True,
                                        stdout=subprocess.PIPE,stderr=subprocess.PIPE)
                self.assertEqual(output.stderr,b"")
                self.assertEqual({p.name for p in target.iterdir()},{"model.py","cases.json"})
                results.append(output.stdout)
        self.assertTrue(results[0])
        self.assertEqual(results[0],results[1])

    def test_schema(self):
        valid = {"package":"K","fallback":"qualified","events":[]}
        for edits in ({"package":"other"},{"fallback":None},{"events":["unknown"]},{"events":"pack"},{"extra":0}):
            with self.subTest(edits=edits),self.assertRaises(ValueError):
                run({**valid,**edits})
