import json
import unittest
from itertools import combinations_with_replacement, product
from pathlib import Path

from model import compare


def view(now=(2,2),h=2):
    return {"session":"B","seq":2,"value":"P","clock":"C","now":list(now),"max_age":h}


def card(sample=(1,1),session="B",seq=3,value="P",clock="C",received=3):
    return {"session":session,"seq":seq,"value":value,"clock":clock,
            "sample":None if sample is None else list(sample),"received":received}


class Record(unittest.TestCase):
    def test_fixed_cards(self):
        data = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
        results = [compare(data["view"],r) for r in data["samples"]]
        self.assertEqual([r["order"] for r in results],[
            "higher-sequence","higher-sequence","other-session","same-key","key-conflict",
            "lower-sequence","higher-sequence","higher-sequence","higher-sequence","higher-sequence"])
        self.assertEqual([r["freshness"] for r in results],[
            "fresh","stale","fresh","fresh","fresh","fresh","ambiguous","clock-unmapped",
            "sample-time-missing","future"])
        self.assertEqual([r["paper_candidate"] for r in results],[True]+[False]*9)
        self.assertEqual(results[6]["age_range"],[3,4])

    def test_enumerated_integer_ages(self):
        intervals = list(combinations_with_replacement(range(5),2))
        checked = 0
        for n,t,h,session,seq in product(intervals,intervals,range(4),("A","B"),(1,2,3)):
            ages = {p-q for p,q in product(range(n[0],n[1]+1),range(t[0],t[1]+1))}
            categories = {"future" if a<0 else "stale" if a>h else "fresh" for a in ages}
            expected = next(iter(categories)) if len(categories)==1 else "ambiguous"
            r = compare(view(n,h),card(t,session,seq))
            self.assertEqual(r["freshness"],expected)
            self.assertEqual(r["age_range"],[min(ages),max(ages)])
            self.assertEqual(r["paper_candidate"],categories=={"fresh"} and (session,seq)==("B",3))
            self.assertIs(r["permits_real_action"],False)
            checked += 1
        self.assertEqual(checked,5400)

    def test_republication_and_missing(self):
        original = card((0,0),received=3)
        late = {**original,"received":99}
        self.assertEqual(compare(view(now=(5,5)),original),compare(view(now=(5,5)),late))
        self.assertEqual(compare(view(),card(None))["freshness"],"sample-time-missing")
        self.assertEqual(compare(view(),card((1,1),clock="D"))["freshness"],"clock-unmapped")
        self.assertEqual(compare(view(),card(seq=2,value="Q"))["order"],"key-conflict")

    def test_shape(self):
        for edits in ({"session":"C"},{"seq":True},{"sample":[3,1]},{"received":None},{"nonce":0}):
            with self.subTest(edits=edits),self.assertRaises(ValueError):
                compare(view(),{**card(),**edits})
