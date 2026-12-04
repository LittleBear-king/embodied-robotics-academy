from copy import deepcopy
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import unittest
from model import audit

D=json.loads(Path(__file__).with_name("cases.json").read_text())


class PaperManifest(unittest.TestCase):
    def test_default_immutable(self):
        x=deepcopy(D)
        self.assertEqual(audit(**x),("paper-material-ready",{"baseline":[],"candidate":[]}))
        self.assertEqual(D,x)

    def test_integrity_versus_pin(self):
        x=deepcopy(D);x["candidate"]["attachments"]["说明"]="另一份"
        self.assertEqual(audit(**x)[1]["candidate"],["integrity"])
        x["candidate"]["declared"]["说明"]=sha256("另一份".encode("utf-8")).hexdigest()
        self.assertEqual(audit(**x)[1]["candidate"],["artifact-pin"])

    def test_approved_but_not_observed(self):
        x=deepcopy(D);x["candidate"]["observed"]["memory"]=4
        self.assertEqual(audit(**x)[1]["candidate"],["observed-drift"])
        x["candidate"]["observed"]=None;x["candidate"]["attested"]=False
        self.assertEqual(audit(**x)[1]["candidate"],["observed-unproved","attestation"])
        x=deepcopy(D);x["candidate"]["plan"]["cpus"]=3
        self.assertEqual(audit(**x)[1]["candidate"],["plan-drift"])

    def test_scope_context_contract(self):
        x=deepcopy(D);x["candidate"]["attachments"].pop("规则")
        self.assertEqual(audit(**x)[1]["candidate"],["artifact-scope"])
        x=deepcopy(D);x["baseline"]["identity"]="同名副本"
        self.assertEqual(audit(**x)[1]["baseline"],["identity"])
        x=deepcopy(D);x["policy"]["change"]={"axis":"memory","value":4}
        with self.assertRaises(ValueError):
            audit(**x)

    def test_independent_mask_membership(self):
        axes=list(D["policy"]["frozen"])
        n=0
        for bits,attested in product(range(2**len(axes)),(False,True)):
            d=deepcopy(D)
            d["candidate"]["attested"]=attested
            # Independent declared-set oracle, one bit means observed that token changed.
            changed={k for j,k in enumerate(axes) if bits&(1<<j)}
            for k in changed:
                value=d["candidate"]["observed"][k]
                d["candidate"]["observed"][k]=value+1 if type(value) is int else value+"-other"
            status,rows=audit(**d)
            acceptable=(bits==0 and attested)
            self.assertEqual(status=="paper-material-ready",acceptable)
            self.assertEqual(set(rows["candidate"]),
                ({"observed-drift"} if changed else set())|({"attestation"} if not attested else set()))
            n+=1
        self.assertEqual(n,2048)

    def test_bad_shape(self):
        d=deepcopy(D);d["candidate"]["observed"]["cpus"]=True
        self.assertEqual(audit(**d)[1]["candidate"],["observed-drift"])
        d=deepcopy(D);d["candidate"]["declared"]["说明"]="not-a-digest"
        with self.assertRaises(ValueError):
            audit(**d)


if __name__=="__main__":
    unittest.main()
