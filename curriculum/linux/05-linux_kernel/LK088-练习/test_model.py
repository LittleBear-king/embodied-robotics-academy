from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import unittest
from model import review

D=json.loads(Path(__file__).with_name("cases.json").read_text())
K=D["range"]


class PatchRange(unittest.TestCase):
    def test_positive_and_unchanged(self):
        d=deepcopy(D)
        state,rows,info=review(**d)
        self.assertEqual(state,"synthetic-range-passed")
        self.assertEqual([rows[x][-1] for x in K],["fixed","preserved","preserved"])
        self.assertEqual(info,(True,[]))
        self.assertEqual(d,D)

    def test_regression_and_missing(self):
        d=deepcopy(D)
        d["candidate"]["events"][K[1]]="未确认"
        d["candidate"]["events"].pop(K[2])
        status,rows,_=review(**d)
        self.assertEqual(status,"blocked")
        self.assertEqual([r[-1] for r in rows.values()],["fixed","regression","candidate-unproved"])

    def test_preflight_independent(self):
        d=deepcopy(D);d["provenance"]["dependencies"].pop("旧反馈约定")
        state,rows,meta=review(**d)
        self.assertEqual((state,meta),("preflight",(True,["旧反馈约定"])))
        self.assertEqual(rows[K[0]][-1],"fixed")
        d=deepcopy(D);d["provenance"]["target"]="不同维护线"
        self.assertEqual(review(**d)[2],(False,[]))

    def test_wrong_context(self):
        for field,value,tag in (("build","旧纸","candidate-identity"),
                ("range",K[:2],"candidate-range"),("coverage",None,"candidate-coverage")):
            d=deepcopy(D);d["candidate"][field]=value
            self.assertEqual(review(**d),(tag,None,None))
        d=deepcopy(D);d["candidate"]["events"]["额外"]="任意"
        self.assertEqual(review(**d),("candidate-extra",None,None))

    def test_independent_sets(self):
        count=0
        for choices in product(range(4),repeat=6):
            d=deepcopy(D)
            table=zip(K,choices[:3],choices[3:],strict=True)
            invalid=set()
            missing=set()
            for id_,old,new in table:
                before=d["matrix"][id_]["before"]
                after=d["matrix"][id_]["after"]
                d["baseline"]["events"][id_]=(before,None,"错误一","错误二")[old]
                d["candidate"]["events"][id_]=(after,None,"错误一","错误二")[new]
                if old!=0 or new==1:
                    missing.add(id_)
                if old==0 and new in (2,3):
                    invalid.add(id_)
            status,rows,_=review(**d)
            self.assertEqual(status,"blocked" if invalid else "incomplete" if missing else "synthetic-range-passed")
            self.assertEqual({k for k,r in rows.items() if r[-1] in ("regression","fix-missed")},invalid)
            self.assertEqual({k for k,r in rows.items() if r[-1] in ("baseline-unproved","candidate-unproved")},missing)
            count+=1
        self.assertEqual(count,4096)

    def test_wrong_value_and_plan(self):
        d=deepcopy(D);d["candidate"]["events"][K[0]]=False
        with self.assertRaises(ValueError):
            review(**d)
        d=deepcopy(D);d["matrix"][K[0]]["after"]=d["matrix"][K[0]]["before"]
        with self.assertRaises(ValueError):
            review(**d)


if __name__=="__main__":
    unittest.main()
