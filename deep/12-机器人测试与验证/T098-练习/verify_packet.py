"""Offline documentary packet verification. No real tests or authority."""
import hashlib
import json
from pathlib import Path
import sys
import unittest

SCOPES = {"toy-count-r1": {"one","two","three"}}

def manifest_for(samples):
    return {"contract":"toy-count-r1","sha256":hashlib.sha256(samples).hexdigest(),
            "use":"local fictional lesson review","expected_bytes":len(samples)}

def review(samples, expected):
    if expected.get("use")!="local fictional lesson review":
        raise ValueError("no authorized uses outside fictional lesson review")
    if len(samples)!=expected.get("expected_bytes") or hashlib.sha256(samples).hexdigest()!=expected.get("sha256"):
        raise ValueError("packet differs from recorded bytes")
    def unique_fields(pairs):
        d={}
        for name, value in pairs:
            if name in d: raise ValueError("duplicate documentary key")
            d[name]=value
        return d
    data=json.loads(samples,object_pairs_hook=unique_fields)
    if data.get("label")!="paper-only" or data.get("contract")!=expected.get("contract"):
        raise ValueError("label or contract mismatch")
    domain=SCOPES.get(data["contract"])
    declared=data["declared"]
    if not domain or len(declared)!=len(domain) or set(declared)!=domain:
        raise ValueError("declared domain changed")
    rows=data["observed"]
    if not rows.keys()<=domain or any(type(x)!=int for x in rows.values()):
        raise ValueError("observations outside paper rule")
    return {"above_toy_limit": sorted(k for k,v in rows.items() if v>4),
            "not_observed":sorted(domain-rows.keys()),"observed":sorted(rows),
            "qualification":False}

HERE=Path(__file__).resolve().parent
def files():
    return (HERE/"samples.json").read_bytes(),json.loads((HERE/"manifest.json").read_text(encoding="utf-8"))

class Test(unittest.TestCase):
    def test_original_fixture(self):
        self.assertEqual(review(*files()),{"above_toy_limit":["two"],"not_observed":["three"],
                                           "observed":["one","two"],"qualification":False})
    def test_tampered_bytes(self):
        s,m=files()
        with self.assertRaisesRegex(ValueError,"recorded bytes"): review(s.replace(b'"two":5',b'"two":4'),m)
    def test_wrong_requested_use(self):
        s,m=files()
        with self.assertRaisesRegex(ValueError,"outside fictional"): review(s,dict(m,use="real qualification"))
    def test_recomputed_digest_does_not_make_new_scope_identical(self):
        s,_=files()
        deleted=s.replace(b',"three"',b'')
        with self.assertRaisesRegex(ValueError,"domain changed"): review(deleted,manifest_for(deleted))
    def test_duplicate_key_and_missing_are_distinct(self):
        s,_=files()
        bad=s.replace(b'"two":5',b'"two":1,"two":5')
        with self.assertRaisesRegex(ValueError,"duplicate"): review(bad,manifest_for(bad))
        self.assertEqual(review(s,manifest_for(s))["not_observed"],["three"])

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1: print(json.dumps(review(*files()),sort_keys=True))
    else: sys.exit("use --test or no argument")
