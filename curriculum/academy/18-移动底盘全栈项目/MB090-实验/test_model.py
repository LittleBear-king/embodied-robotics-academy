from copy import deepcopy
from itertools import product
from pathlib import Path
import json
import unittest

from model import fingerprint,verify,classify

DATA=json.loads(Path(__file__).with_name("cases.json").read_text())


def event_min(h,d,b,c):
    eligible=[(t,priority,tag) for t,priority,tag in
              ((b,1,"complete"),(c,0,"withdrawn"))
              if t is not None and 0<=t<=h and t<d]
    return min(eligible)[2] if eligible else ("timeout" if d<=h else "pending")


class Paper(unittest.TestCase):
    def test_three_and_false_consensus(self):
        result=verify(DATA)
        self.assertTrue(result["accepted"])
        self.assertEqual(result["reports"],[DATA["records"]["expected"]]*3)
        self.assertEqual(verify(dict(DATA,location_hint="station B")),result)
        def stable_wrong(rows,i):
            return dict(classify(rows),Q2="complete")
        self.assertEqual(verify(DATA,stable_wrong)["cause"],"reference mismatch")
        def only_one_wrong(rows,i):
            return stable_wrong(rows,i) if i==1 else classify(rows)
        self.assertEqual(verify(DATA,only_one_wrong)["cause"],"not repeated")

    def test_package_negatives(self):
        p=deepcopy(DATA)
        del p["records"]["rule"]
        self.assertEqual(verify(p)["cause"],"inventory mismatch")
        p=deepcopy(DATA);p["records"]["leftover"]={}
        self.assertEqual(verify(p)["cause"],"inventory mismatch")
        p=deepcopy(DATA);p["records"]["rule"]="other"
        self.assertEqual(verify(p)["cause"],"fingerprint mismatch")
        p["manifest"]["rule"]=fingerprint("other")
        self.assertEqual(verify(p)["cause"],"unsupported rule")
        p=deepcopy(DATA)
        p["records"]["cases"][0][3]=None
        p["manifest"]["cases"]=fingerprint(p["records"]["cases"])
        self.assertEqual(verify(p)["cause"],"invalid classroom task")

    def test_independent_times(self):
        n=0
        for h,d,b,c in product(range(7),range(1,7),(None,*range(7)),(None,*range(7))):
            row=["Q",h,d,0 if b is not None else None,b,c]
            self.assertEqual(classify([row])["Q"],event_min(h,d,b,c))
            n+=1
        self.assertEqual(n,2688)
