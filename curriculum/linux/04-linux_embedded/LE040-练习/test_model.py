from collections import Counter
from itertools import combinations_with_replacement, product
import json
from pathlib import Path
import unittest

from model import check, evaluate, saving

PACK = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
ROWS = {r["name"]:{**PACK["base"],**r["changes"]} for r in PACK["cases"]}
SPEC = PACK["spec"]


class Handoff(unittest.TestCase):
    def test_clean_and_off_contract_config(self):
        a,b = (evaluate(SPEC,ROWS[n]) for n in ("clean","root-driver-lost"))
        self.assertEqual((a["decision"],a["delta"],a["changes"]),
                         ("accept",[12,21],{"DIAG":["y","n"],"TRACE":["m","n"]}))
        self.assertEqual((b["decision"],b["changes"]["BUS"],b["gates"]["size"]),
                         ("reject",["y","n"],"pass"))

    def test_built_B_is_not_packed_B(self):
        a,b = (evaluate(SPEC,ROWS[n]) for n in ("built-B-packed-A","readback-missing"))
        self.assertEqual(a["bundle_parts"],dict(built="pass",packed="fail",readback="fail"))
        self.assertEqual((a["decision"],b["decision"],b["bundle_parts"]["readback"]),
                         ("reject","hold","unknown"))

    def test_restoration_is_independent(self):
        for name,want in (("recovery-data-unknown","hold"),("wrong-restore-goal","reject")):
            r = evaluate(SPEC,ROWS[name])
            self.assertEqual((r["decision"],r["gates"]["bundle"]),(want,"pass"))

    def test_identity_and_measurement_scope(self):
        a = evaluate(SPEC,ROWS["foreign"])
        self.assertEqual((a["bound"],a["decision"]), (False,"reject"))
        self.assertEqual(sum(v == "unknown" for v in a["gates"].values()),6)
        b = evaluate(SPEC,ROWS["wrong-measurement-boundary"])
        self.assertEqual((b["delta"],b["decision"]),(None,"hold"))
        self.assertEqual(evaluate(SPEC,ROWS["savings-cross"])["delta"],[5,17])
        self.assertEqual(evaluate(SPEC,ROWS["savings-fail"])["delta"],[2,8])

    def test_independent_gate_matrix(self):
        count = Counter()
        for row in product(("pass","fail","unknown"),repeat=7):
            mismatches = {i for i,v in enumerate(row) if v == "fail"}
            missing = {i for i,v in enumerate(row) if v == "unknown"}
            want = "reject" if mismatches else "hold" if missing else "accept"
            self.assertEqual(check(row),want)
            count[want]+=1
        self.assertEqual(count,dict(accept=1,hold=127,reject=2059))

    def test_independent_savings_worlds(self):
        spans = [list(x) for x in combinations_with_replacement(range(5),2)]
        worlds = 0
        oracle = {frozenset({True}):"pass",frozenset({False}):"fail",
                  frozenset({True,False}):"unknown"}
        for old,new,limit in product(spans,spans,range(-2,4)):
            values = [x-y for x in range(old[0],old[1]+1) for y in range(new[0],new[1]+1)]
            expected = oracle[frozenset(v>=limit for v in values)]
            self.assertEqual(saving(old,new,limit),(expected,[min(values),max(values)]))
            worlds += 1
        self.assertEqual(worlds,1350)


if __name__ == "__main__":
    unittest.main()
