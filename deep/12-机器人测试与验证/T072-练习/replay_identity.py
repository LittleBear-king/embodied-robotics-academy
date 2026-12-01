"""Exact-byte paper replay identity checks. In-memory sample only."""
from dataclasses import dataclass, replace
from hashlib import sha256
import json
import unittest
import sys

ROLES=("data","environment","fixture")
KNOWN={"r1":(b'{"input":[1,2]}\n',b'engine=paper;r1\n',b"expect total=3\n"),
       "r2":(b'{"input":[1,3]}\n',b'engine=paper;r2\n',b"expect total=4\n")}

@dataclass(frozen=True)
class Entry:
    role: str
    revision: str
    hash: str

# Independently recorded with a separate exact-byte digest check.
PINS={
    "r1":(
        Entry("data","r1","975a88278db0bd189246d22d12c48b73ac8af82934610abd287834a3ebca4404"),
        Entry("environment","r1","1d106af163a7a00db9d1eaf1ddfe239da0906cfd789e9a104fff60d3278d99d7"),
        Entry("fixture","r1","88be4438ba170a6fe7da8d24922557bc954d3ec391f2bd660314cf2880fc187b"),
    ),
    "r2":(
        Entry("data","r2","4852fd9c23fc954a56c6f11237164c0a17348232618c61ab797d2254b6c1091f"),
        Entry("environment","r2","31b3f9b9b96cbe7580d09846a70c4b1bcf8acd6221c68d2dc83e704d138ce5ac"),
        Entry("fixture","r2","b45e6f4e836dc78feceb5cb06419d81dd38fbf3f189e8ac1cf74e1c3aee5ddab"),
    ),
}

def serialize(entries):
    return json.dumps([dict(role=e.role,revision=e.revision,sha256=e.hash)
                       for e in sorted(entries,key=lambda x:x.role)],
                      sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("ascii")

def review(target, entries, payloads, pins=PINS):
    if target not in pins: return "unknown target"
    by_role={e.role:e for e in entries}
    if len(by_role)!=len(entries) or set(by_role)!=set(ROLES) or set(payloads)!=set(ROLES):
        return "missing, duplicate or foreign role"
    for role in ROLES:
        e=by_role[role]
        if e.revision!=target: return "wrong revision"
        if sha256(payloads[role]).hexdigest()!=e.hash: return "byte mismatch"
    if serialize(entries)!=serialize(pins[target]): return "not the pinned package"
    return "identity matches; behavior not evaluated"

class Tests(unittest.TestCase):
    def payload(self,r): return dict(zip(ROLES,KNOWN[r]))
    def test_explicit_history_still_valid(self):
        self.assertEqual(review("r1",PINS["r1"],self.payload("r1")),
                         "identity matches; behavior not evaluated")
        self.assertEqual(review("r2",PINS["r1"],self.payload("r1")),"wrong revision")
    def test_mixed_environment_rejected(self):
        p=self.payload("r2")
        p["environment"]=self.payload("r1")["environment"]
        self.assertEqual(review("r2",PINS["r2"],p),"byte mismatch")
    def test_new_self_consistent_bytes_not_external_pin(self):
        p=self.payload("r2")
        p["data"]=b'{"input":[9]}\n'
        e=tuple(replace(x,hash=sha256(p[x.role]).hexdigest()) for x in PINS["r2"])
        self.assertEqual(review("r2",e,p),"not the pinned package")
    def test_role_and_order(self):
        e=PINS["r1"]
        self.assertEqual(serialize(e),serialize(tuple(reversed(e))))
        self.assertEqual(review("r1",e+(e[0],),self.payload("r1")),
                         "missing, duplicate or foreign role")
    def test_unknown_target_and_missing_payload(self):
        e=PINS["r1"]
        self.assertEqual(review("unknown",e,self.payload("r1")),"unknown target")
        p=self.payload("r1")
        p.pop("fixture")
        self.assertEqual(review("r1",e,p),"missing, duplicate or foreign role")

    def test_text_equivalence_not_byte_equivalence(self):
        p=self.payload("r1")
        fresh=b'{ "input": [1, 2] }'
        self.assertEqual(json.loads(p["data"]),json.loads(fresh))
        p["data"]=fresh
        self.assertEqual(review("r1",PINS["r1"],p),"byte mismatch")

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for target,pack in (("r1","r1"),("r2","r1"),("r2","r2")):
            print(target,pack,review(target,PINS[pack],dict(zip(ROLES,KNOWN[pack]))))
        print("paper files only; no actual replay or approval")
    else: sys.exit("use --test or no argument")
