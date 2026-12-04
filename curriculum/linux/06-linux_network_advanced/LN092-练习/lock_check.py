"""Exact-byte package and interface check, purely local classroom fixture."""
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import sys
import unittest

APPROVED_FIXTURE_SHA = "a03d71d0385b691f3deab687cbfb26c08023fce99df0d992c787ec75c715e5e3"
NAMES = ("interface.json","sample.json")
SEMANTICS = {
    "scope":"offline-synthetic", "schema":"timing/1", "implementation":"2.4.1",
    "origin":"request_admitted", "destination":"application_visible",
    "clock":"test-epoch-1", "unit":"ms",
}
FIELDS = {"scope","schema","clock","request","observation","admitted","visible"}


def digest(blob):
    return sha256(blob).hexdigest()


def json_obj(raw):
    def unique(pairs):
        result={}
        for key,val in pairs:
            if key in result:
                raise ValueError("duplicate key")
            result[key]=val
        return result

    def reject_number(_):
        raise ValueError("non-JSON number")

    value=json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=reject_number)
    if type(value) is not dict:
        raise ValueError("expected object")
    return value


def verify(lock_bytes, expected_lock, blobs):
    if expected_lock is None:
        return {"stage":"NO_APPROVAL"}
    if digest(lock_bytes) != expected_lock:
        return {"stage":"LOCK_MISMATCH"}
    try:
        lock=json_obj(lock_bytes)
        recognized=(set(lock)=={"lock_version","artifacts"} and lock["lock_version"]=="ln092-lock/1"
                    and type(lock["artifacts"]) is dict and set(lock["artifacts"])==set(NAMES))
    except (UnicodeError,ValueError):
        recognized=False
    if not recognized:
        return {"stage":"INVALID_LOCK"}
    if set(blobs)!=set(NAMES):
        return {"stage":"ASSET_SET_MISMATCH"}
    for name in NAMES:
        item=lock["artifacts"][name]
        if (type(item) is not dict or set(item)!={"bytes","sha256"} or
            type(item["bytes"]) is not int or item["bytes"]<0 or
            type(item["sha256"]) is not str or len(item["sha256"])!=64 or
            any(c not in "0123456789abcdef" for c in item["sha256"])):
            return {"stage":"INVALID_LOCK"}
        blob=blobs[name]
        if len(blob)!=item["bytes"] or digest(blob)!=item["sha256"]:
            return {"stage":"CONTENT_MISMATCH","asset":name}
    try:
        contract=json_obj(blobs["interface.json"])
        row=json_obj(blobs["sample.json"])
    except (UnicodeError,ValueError):
        return {"stage":"INVALID_JSON"}
    if contract!=SEMANTICS or set(row)!=FIELDS or any(row[k]!=contract[k] for k in ("scope","schema","clock")):
        return {"stage":"INTERFACE_MISMATCH"}
    if type(row["request"]) is not str or not row["request"] or type(row["admitted"]) is not int or row["admitted"]<0:
        return {"stage":"INVALID_ROW"}
    if row["observation"]=="unknown" and row["visible"] is None:
        return {"stage":"VERIFIED_BUNDLE_UNKNOWN_OBSERVATION"}
    if row["observation"]!="known" or type(row["visible"]) is not int or row["visible"]<row["admitted"]:
        return {"stage":"INVALID_ROW"}
    return {"stage":"VERIFIED_FIXTURE","delay_ms":row["visible"]-row["admitted"]}


def fixture():
    home=Path(__file__).resolve().parent
    return (home/"lock.json").read_bytes(), {name:(home/name).read_bytes() for name in NAMES}


def fixture_lock(blobs):
    # Test helper for different assumed approvals, not a general packaging utility.
    return json.dumps({"lock_version":"ln092-lock/1","artifacts":{
        k:{"bytes":len(v),"sha256":digest(v)} for k,v in blobs.items()
    }},sort_keys=True).encode("utf-8")


def local_branch(blobs):
    x=fixture_lock(blobs)
    return verify(x,digest(x),blobs)


def dump(obj):
    return json.dumps(obj,sort_keys=True).encode("utf-8")


def report():
    lock,blobs=fixture()
    space=dict(blobs,**{"interface.json":blobs["interface.json"]+b" "})
    alt=dict(blobs,**{"interface.json":dump(dict(SEMANTICS,destination="worker_completed"))})
    unknown=json_obj(blobs["sample.json"])
    unknown.update(observation="unknown",visible=None)
    return {
      "baseline":verify(lock,APPROVED_FIXTURE_SHA,blobs),
      "missing_pin":verify(lock,None,blobs),
      "whitespace_old_lock":verify(lock,APPROVED_FIXTURE_SHA,space),
      "same_semantics_repacked_old_approval":verify(fixture_lock(space),APPROVED_FIXTURE_SHA,space),
      "same_semantics_separately_approved":local_branch(space),
      "different_endpoint_separately_approved_bytes":local_branch(alt),
      "approved_unknown_observation":local_branch(dict(blobs,**{"sample.json":dump(unknown)})),
    }


class Tests(unittest.TestCase):
    def test_fixed(self):
        r=report()
        self.assertEqual(r["baseline"],{"stage":"VERIFIED_FIXTURE","delay_ms":3})
        self.assertEqual({k:v["stage"] for k,v in r.items()},
            {"baseline":"VERIFIED_FIXTURE","missing_pin":"NO_APPROVAL","whitespace_old_lock":"CONTENT_MISMATCH",
             "same_semantics_repacked_old_approval":"LOCK_MISMATCH",
             "same_semantics_separately_approved":"VERIFIED_FIXTURE",
             "different_endpoint_separately_approved_bytes":"INTERFACE_MISMATCH",
             "approved_unknown_observation":"VERIFIED_BUNDLE_UNKNOWN_OBSERVATION"})

    def test_independent_semantic_word_vector(self):
        _,blobs=fixture()
        choices=(("timing/1","timing/2"),("2.4.1","2.4.2"),("request_admitted","socket_read"),
                 ("application_visible","worker_completed"),("test-epoch-1","test-epoch-2"),("ms","us"))
        keys=("schema","implementation","origin","destination","clock","unit")
        for bits in product(range(2),repeat=len(keys)):
            altered=dict(SEMANTICS,**{k:c[b] for k,c,b in zip(keys,choices,bits)})
            row=dict(json_obj(blobs["sample.json"]),schema=altered["schema"],clock=altered["clock"])
            z=local_branch({"interface.json":dump(altered),"sample.json":dump(row)})
            self.assertEqual(z["stage"],"INTERFACE_MISMATCH" if any(bits) else "VERIFIED_FIXTURE")

    def test_bad_presence_type_and_values(self):
        lock,blobs=fixture()
        self.assertEqual(verify(lock,APPROVED_FIXTURE_SHA,{"sample.json":blobs["sample.json"]})["stage"],"ASSET_SET_MISMATCH")
        for updates in ({"admitted":True},{"visible":1.0},{"visible":0},{"visible":None},
                        {"observation":"unknown"},{"request":""}):
            row=dict(json_obj(blobs["sample.json"]),**updates)
            self.assertEqual(local_branch(dict(blobs,**{"sample.json":dump(row)}))["stage"],"INVALID_ROW")
        b=blobs["sample.json"].replace(b'"clock":',b'"clock":"other","clock":',1)
        self.assertEqual(local_branch(dict(blobs,**{"sample.json":b}))["stage"],"INVALID_JSON")

    def test_invalid_matching_lock_and_baseline_stability(self):
        lock,blobs=fixture()
        wrong=b'{"lock_version":"ln092-lock/1","artifacts":{}}'
        self.assertEqual(verify(wrong,digest(wrong),blobs)["stage"],"INVALID_LOCK")
        self.assertEqual(verify(lock,APPROVED_FIXTURE_SHA,dict(reversed(list(blobs.items())))),
                         verify(lock,APPROVED_FIXTURE_SHA,blobs))


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main(verbosity=2)
