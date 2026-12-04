"""Audit only the included invented record ledger; no networking or packet I/O."""
from collections import Counter
from itertools import permutations, product
from pathlib import Path
import json
import sys
import unittest


def fixture():
    return json.loads(Path(__file__).with_name("sources.json").read_text())


def classify(p):
    if p["scope"]!="offline-paper-receipts-only":
        raise ValueError("this checker accepts the paper exercise only")
    m=p["manifest"]
    if any(set(v)!={"artifact","kind","clock"} or not v["artifact"] or
           v["kind"]!="enumerated" or v["clock"]!="grid/1" for v in m.values()):
        raise ValueError("bad fixture manifest")
    plan={tuple(r) for r in p["plan"]}
    if len(plan)!=len(p["plan"]) or any(s not in m or type(ep) is not int or
           ep<1 or type(req) is not str or not req for s,ep,req in plan):
        raise ValueError("bad fixture plan")
    unique={}
    duplicates=0
    for r in p["events"]:
        if len(r)!=8:
            raise ValueError("bad event shape")
        eid,s,ep,req,kind,n,parent,t=r
        if (type(eid) is not str or not eid or type(s) is not str or type(req) is not str or not req or
            type(ep) is not int or ep<1 or type(n) is not int or n<1 or
            type(t) is not int or t<0 or kind not in ("original","retry","derived") or
            (parent is not None and (type(parent) is not str or not parent))):
            raise ValueError("bad event fields")
        if eid in unique:
            if r!=unique[eid]:
                raise ValueError("conflicting receipts for one event identity")
            duplicates+=1
        else:
            unique[eid]=r
    labels={}
    eligible={}
    for eid,r in unique.items():
        if r[1] not in m:
            labels[eid]="unknown_source"
        elif tuple(r[1:4]) not in plan:
            labels[eid]="outside_plan"
        else:
            eligible[eid]=r
    originals={eid:r for eid,r in eligible.items() if r[4:7]==["original",1,None]}
    counts=Counter(tuple(r[1:4]) for r in originals.values())
    accepted={}
    for eid,r in originals.items():
        if counts[tuple(r[1:4])]>1:
            labels[eid]="ambiguous_original"
        else:
            labels[eid]="original"
            accepted[eid]=r
    retry_counts=Counter(tuple(r[1:4]) for r in eligible.values() if r[4:6]==["retry",2])
    for eid,r in eligible.items():
        if eid in labels:
            continue
        parent=accepted.get(r[6])
        bound=(parent is not None and r[1:4]==parent[1:4] and r[7]>=parent[7])
        if bound and r[4:6]==["retry",2] and retry_counts[tuple(r[1:4])]==1:
            labels[eid]="retry"
        elif bound and r[4:6]==["derived",1]:
            labels[eid]="derived"
        else:
            labels[eid]="lineage_unresolved"
    found={tuple(r[1:4]) for r in accepted.values()}
    ct=Counter(labels.values())
    return {"planned":len(plan),"receipt_rows":len(p["events"]),"duplicate_rows":duplicates,
        "unique_event_rows":len(unique),"confirmed_origins":len(found),"originals_unwitnessed":len(plan-found),
        "observed_attempts":ct["original"]+ct["retry"],"derived_rows":ct["derived"],
        "labels":labels,"disputed_or_offscope":sum(n for k,n in ct.items() if k not in ("original","retry","derived"))}


class Tests(unittest.TestCase):
    def test_baseline(self):
        r=classify(fixture())
        for key,n in dict(planned=4,receipt_rows=8,duplicate_rows=1,unique_event_rows=7,
                          confirmed_origins=3,originals_unwitnessed=1,observed_attempts=4,
                          derived_rows=1,disputed_or_offscope=2).items():
            self.assertEqual(r[key],n)
        self.assertEqual(r["labels"]["r6"],"outside_plan")
        self.assertEqual(r["labels"]["r7"],"unknown_source")

    def test_permute_first_five(self):
        p=fixture()
        rows=p["events"]
        expected=classify(p)
        for order in permutations(rows[:5]):
            p["events"]=[*order,*rows[5:]]
            self.assertEqual(classify(p),expected)

    def test_checks_for_subsets(self):
        p=fixture()
        raw=p["events"][:5]
        for a,b,c,d,e in product((0,1), repeat=5):
            p["events"]=[r for r, keep in zip(raw,(a,b,c,d,e)) if keep]
            result=classify(p)
            self.assertEqual(result["confirmed_origins"],a+b+c)
            self.assertEqual(result["originals_unwitnessed"],4-a-b-c)
            self.assertEqual(result["observed_attempts"],a+b+c+a*d)
            self.assertEqual(result["derived_rows"],a*e)
            self.assertEqual(result["disputed_or_offscope"],(1-a)*(d+e))

    def test_ambiguity_and_bad_inputs(self):
        p=fixture()
        p["events"].append(["other","PAPER-A",1,"1","original",1,None,1])
        self.assertEqual(classify(p)["labels"]["r1"],"ambiguous_original")
        self.assertEqual(classify(p)["labels"]["r4"],"lineage_unresolved")
        p=fixture()
        p["events"][4][6]="r3"   # same local sequence but different source
        self.assertEqual(classify(p)["labels"]["r5"],"lineage_unresolved")
        for row in (["r1","PAPER-A",1,"1","original",1,None,1],
                    ["bad","PAPER-A",True,"1","original",1,None,0]):
            p=fixture()
            p["events"].append(row)
            with self.assertRaises(ValueError):
                classify(p)


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(classify(fixture()),sort_keys=True))
    else:
        unittest.main(verbosity=2)
