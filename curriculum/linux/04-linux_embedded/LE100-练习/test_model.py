import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from itertools import combinations, product
from pathlib import Path

from model import inventory_ok, marks


EXPECTED_ROLES = (("inventory","producer"),("replay","reviewer"),("oracle","reviewer"),
                  ("delivery","producer"),("receipt","reviewer"),("risk","owner"))
VALUES = {frozenset():"missing",frozenset({"yes"}):"supported",
          frozenset({"no"}):"refuted",frozenset({"yes","no"}):"conflict"}
BASE = Path(__file__).resolve().parent
CHECK_FILES = ("model.py","cases.json","evidence_manifest.json")


class Archive(unittest.TestCase):
    def test_frozen(self):
        rows = json.loads((BASE/"cases.json").read_text(encoding="utf-8"))
        r = [marks(c) for c in rows]
        self.assertEqual([v["decision"] for v in r],
                         ["paper-archive-ready","pending","pending","blocked","conflict","pending"])
        self.assertEqual(r[1]["excluded"],[[4,["wrong-role"]]])
        self.assertEqual(r[2]["excluded"],[[4,["different-revision"]]])
        self.assertEqual(r[3]["stages"]["risk"],"refuted")
        self.assertEqual(r[4]["stages"]["inventory"],"conflict")

    def test_independent_decision_lattice(self):
        cards = [[name,"R1",role,mark] for name,role in EXPECTED_ROLES for mark in ("yes","no")]
        rank = {"supported":0,"missing":1,"refuted":2,"conflict":3}
        decisions = ("paper-archive-ready","pending","blocked","conflict")
        checked = 0
        for n in range(len(cards)+1):
            for subset in combinations(cards,n):
                want = {k:VALUES[frozenset(c[3] for c in subset if c[0]==k)] for k,_ in EXPECTED_ROLES}
                got = marks(list(subset))
                self.assertEqual(got["stages"],want)
                self.assertEqual(got["decision"],decisions[max(rank[x] for x in want.values())])
                self.assertEqual(got["residual_risks"],
                                 ["board-recovery-unmeasured","data-return-unmeasured","actual-release-not-run"])
                self.assertEqual(got["actual_release"],"not-run")
                self.assertIs(got["permits_real_action"],False)
                checked += 1
        self.assertEqual(checked,4096)

    def test_role_revision(self):
        for (stage,owner),role,revision in product(EXPECTED_ROLES,("producer","reviewer","owner"),("R1","R2")):
            r = marks([[stage,revision,role,"yes"]])
            in_scope = role==owner and revision=="R1"
            self.assertEqual(r["stages"][stage],"supported" if in_scope else "missing")
            self.assertEqual(not r["excluded"],in_scope)

    def test_clean_independent_receipts(self):
        outputs = []
        self.assertTrue(inventory_ok(BASE))
        for mode in ("-IB","-IOB"):
            with tempfile.TemporaryDirectory(dir=BASE,prefix="le100-paper-") as tmp:
                target = Path(tmp)
                self.assertEqual(list(target.iterdir()),[])
                for name in CHECK_FILES:
                    shutil.copyfile(BASE/name,target/name)
                self.assertTrue(inventory_ok(target))
                r = subprocess.run([sys.executable,mode,"model.py"],cwd=target,
                                   capture_output=True,check=True)
                self.assertEqual(r.stderr,b"")
                self.assertEqual({p.name for p in target.iterdir()},set(CHECK_FILES))
                outputs.append(r.stdout)
                with (target/"cases.json").open("ab") as handle:
                    handle.write(b" ")
                self.assertFalse(inventory_ok(target))
        self.assertTrue(outputs[0])
        self.assertEqual(outputs[0],outputs[1])
