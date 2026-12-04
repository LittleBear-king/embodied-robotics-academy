from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import unittest
from model import match,reference,verify

D=json.loads(Path(__file__).with_name("cases.json").read_text())


class PaperAbi(unittest.TestCase):
    def test_default_and_unchanged(self):
        d=deepcopy(D)
        tag,m=verify(**d)
        self.assertEqual(tag,"old-view-preserved")
        self.assertEqual([len(m[k]) for k in ("old->old","old->new","new->old","new->new")],[3,3,1,1])
        self.assertTrue(all(s=="match" for bucket in m.values() for _,s in bucket))
        self.assertEqual(d,D)

    def test_semantics_not_name(self):
        for k,v in (("unit","另格"),("amount",4),("result","queued"),("effect","未置")):
            d=deepcopy(D);d["candidate"]["replies"]["非整组"][k]=v
            self.assertEqual(verify(**d)[0],"old-view-drift")
        d=deepcopy(D);d["candidate"]["replies"]["边界外"]["effect"]="预约"
        self.assertEqual(verify(**d)[0],"old-view-drift")
        d=deepcopy(D);d["old_contract"]["optional"]=[]
        self.assertEqual(verify(**d)[0],"old-view-drift")

    def test_missing_baseline_scope_and_identity(self):
        d=deepcopy(D);d["baseline"]["replies"].pop("最小")
        self.assertEqual(verify(**d)[0],"baseline-unproved")
        d=deepcopy(D);d["candidate"]["replies"].pop("非整组")
        self.assertEqual(verify(**d)[0],"old-view-unproved")
        d=deepcopy(D);d["candidate"]["scope"].append("额外")
        self.assertEqual(verify(**d)[0],"candidate-scope")
        d=deepcopy(D);d["candidate"]["build"]="旧纸"
        self.assertEqual(verify(**d)[0],"candidate-identity")

    def test_direction_separate(self):
        d=deepcopy(D);d["candidate"]["replies"].pop("新项")
        tag,m=verify(**d)
        self.assertEqual(tag,"old-view-preserved")
        self.assertEqual(m["new->new"],[["新项","unproved"]])
        self.assertEqual(m["new->old"],[["新项","match"]])
        self.assertEqual(reference(["延时",5],False),("unsupported",None,"格","未置"))

    def test_independent_amplitude_tiles_and_projection(self):
        count=0
        # Builds valid quantum buckets from lattice tiles, never using an integer division.
        q={0:0}
        for end in range(4,25,4):
            q.update({t:end for t in range(end-3,end+1)})
        for amount,kind,modern,opt,unit_ok,effect_ok,result_ok in product(
                range(-3,29),("普通","延时"),(False,True),(False,True),
                (False,True),(False,True),(False,True)):
            if kind=="延时" and not modern:
                truth=("unsupported",None,"格","未置")
            elif amount not in q:
                truth=("invalid",None,"格","未置")
            else:
                truth=("accepted",q[amount],"格",{"普通":"预约","延时":"预约延时"}[kind])
            self.assertEqual(reference([kind,amount],modern),truth)
            c={"result":truth[0] if result_ok else "unknown","amount":truth[1],
               "unit":truth[2] if unit_ok else "other","effect":truth[3] if effect_ok else "other",
               "注记":"可选"}
            expected="shape" if not opt else "match" if all((unit_ok,effect_ok,result_ok)) else "drift"
            self.assertEqual(match(truth,c,["注记"] if opt else []),expected)
            count+=1
        self.assertEqual(count,2048)

    def test_bad_shape(self):
        for fields in ({}, {"result":"accepted","amount":True,"unit":"格","effect":"预约"}):
            self.assertEqual(match(("accepted",1,"格","预约"),fields,[]),"shape")
        with self.assertRaises(ValueError):
            reference(["普通",True],False)


if __name__=="__main__":
    unittest.main()
