"""All inputs synthetic. Keeps original fixture frozen; makes derived test view."""
from dataclasses import dataclass
from hashlib import sha256
import json
import unittest
import sys

@dataclass(frozen=True)
class Row:
    stage: str
    actor: str
    tick: int
    decoration: str

RAW=(Row("candidate","toy-alpha",2,"invented banner"),
     Row("context","toy-beta",3,"invented theme"),
     Row("start","toy-alpha",4,"invented UI text"),
     Row("observation","toy-beta",8,"invented annotation"))
EXPECTED_RAW='52de5de29b85f832a06e8aaca0e17a92e0cb4606e7ab9f9f07d6fd55520fb6d8'

def wire(rows):
    return json.dumps([list((r.stage,r.actor,r.tick,r.decoration)) for r in rows],
                      separators=(",",":"),ensure_ascii=True).encode("ascii")

def fingerprint(rows): return sha256(wire(rows)).hexdigest()

def replay(rows):
    stages={r.stage:r for r in rows}
    if len(stages)!=len(rows) or not all(k in stages for k in ("candidate","start","observation")):
        return "insufficient identity or evidence"
    a,b,c=(stages[k] for k in ("candidate","start","observation"))
    if not (a.tick<b.tick<=c.tick and a.actor==b.actor and c.actor!=b.actor):
        return "relationship not supported"
    return "timing witness" if c.tick-b.tick>3 else "no timing witness"

def transform(rows):
    first=rows[0].tick
    names={name:f"paper-{i}" for i,name in enumerate(dict.fromkeys(r.actor for r in rows))}
    return tuple(Row(r.stage,names[r.actor],r.tick-first,"") for r in rows)

def minimum(rows):
    staged=transform(rows)
    return tuple(r for r in staged if r.stage!="context")

class Tests(unittest.TestCase):
    def test_original_stays_immutable(self):
        self.assertEqual(fingerprint(RAW),EXPECTED_RAW)
        copy=minimum(RAW)
        self.assertNotEqual(fingerprint(copy),fingerprint(RAW))
        self.assertEqual(fingerprint(RAW),EXPECTED_RAW)
        self.assertTrue(all(not r.decoration and r.actor.startswith("paper-") for r in copy))
    def test_independent_manual_difference_and_same_category(self):
        self.assertEqual((RAW[3].tick-RAW[2].tick),4)
        self.assertEqual(replay(RAW),"timing witness")
        self.assertEqual(replay(minimum(RAW)),replay(RAW))
    def test_removing_real_link_not_a_pass(self):
        for stage in ("candidate","start","observation"):
            self.assertEqual(replay(tuple(r for r in minimum(RAW) if r.stage!=stage)),
                             "insufficient identity or evidence")
    def test_coarse_time_changes_outcome(self):
        x=minimum(RAW)
        y=x[:2]+(Row(x[2].stage,x[2].actor,x[1].tick+3,""),)
        self.assertEqual(replay(y),"no timing witness")
    def test_same_actor_or_reverse_not_equivalent(self):
        a,b,c=minimum(RAW)
        self.assertEqual(replay((a,b,Row(c.stage,b.actor,c.tick,""))),
                         "relationship not supported")
        self.assertEqual(replay((a,b,Row(c.stage,c.actor,b.tick-1,""))),
                         "relationship not supported")

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for label,rows in (("original toy",RAW),("derived toy",minimum(RAW))):
            print(label,fingerprint(rows),replay(rows))
        print("No collection, actual disclosure, or real physical conclusion")
    else: sys.exit("use --test or no argument")
