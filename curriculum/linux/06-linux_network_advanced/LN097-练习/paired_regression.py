"""Frozen in-memory differential regression cards; no I/O or real measurement."""
from dataclasses import dataclass, replace
from itertools import permutations, product
import json
import sys
import unittest


@dataclass(frozen=True)
class Plan:
    key: str
    role: str
    deadline: int


@dataclass(frozen=True)
class Row:
    key: str
    state: str
    mode: str | None
    delay: int | None


META=("paper-case-1","schedule-v1","cell","offered-to-visible","deadline-v1","parts-v1")
PLAN=(Plan("A1","A",6),Plan("A2","A",6),Plan("B1","B",8),Plan("B2","B",8))
BASE=(Row("A1","complete","full",5),Row("A2","reject",None,None),
      Row("B1","complete","full",7),Row("B2","reject",None,None))


def validate(plan, rows):
    p={x.key:x for x in plan}
    if len(p)!=len(plan) or any(type(x.key) is not str or not x.key or x.role not in ("A","B") or
        type(x.deadline) is not int or x.deadline<0 for x in plan):
        raise ValueError("invalid opportunity contract")
    out={}
    for r in rows:
        if r.key not in p or r.key in out:
            raise ValueError("uncorrelated or duplicate row")
        if r.state=="complete":
            if r.mode not in ("full","base") or type(r.delay) is not int or r.delay<0:
                raise ValueError("invalid completion")
        elif r.state!="reject" or r.mode is not None or r.delay is not None:
            raise ValueError("invalid rejection")
        out[r.key]=r
    return out


def compare(plan, left, right, lmeta=META, rmeta=META):
    if lmeta!=rmeta or lmeta!=META:
        return {"verdict":"INCOMPARABLE_CONTRACT"}
    a=validate(plan,left)
    b=validate(plan,right)
    losses=[]
    gains=[]
    missing=[]
    delta={}
    quality=[]
    slow=[]
    late=[]
    for p in plan:
        x,y=a.get(p.key),b.get(p.key)
        if y and y.state=="complete" and y.delay>p.deadline:
            late.append(p.key)
        if x is None or y is None:
            missing.append(p.key)
            continue
        if x.state=="complete" and y.state=="reject":
            losses.append(p.key)
        if x.state=="reject" and y.state=="complete":
            gains.append(p.key)
        if x.state==y.state=="complete":
            if x.mode!=y.mode:
                quality.append(p.key)
                continue
            delta[p.key]=y.delay-x.delay
            if delta[p.key] > (1 if p.role=="A" else 2):
                slow.append(p.key)
    def stats(rows):
        vis=[r.delay for r in rows.values() if r.state=="complete"]
        return {"known_rows":len(rows),"complete":len(vis),"max_observed_delay":max(vis,default=None)}
    known=bool(losses or quality or slow or late)
    return {"verdict":"REGRESSION" if known else "UNKNOWN" if missing or not plan else "MATCHED_CONTRACT",
            "lost":sorted(losses),"added":sorted(gains),"missing":sorted(missing),
            "quality_changed":sorted(quality),"paired_delay_delta":delta, "slow":sorted(slow),
            "candidate_late":sorted(late),"baseline_summary":stats(a),"candidate_summary":stats(b)}


def report():
    faster=(replace(BASE[0],delay=4),BASE[1],replace(BASE[2],delay=6),BASE[3])
    swapped=(Row("A1","reject",None,None),Row("A2","complete","full",5),BASE[2],BASE[3])
    downgraded=(replace(BASE[0],mode="base",delay=2),*BASE[1:])
    slow=(replace(BASE[0],delay=7),*BASE[1:])
    added=(*BASE[:3],Row("B2","complete","full",8))
    return {
        "same":compare(PLAN,BASE,BASE),
        "faster":compare(PLAN,BASE,faster),
        "swapped":compare(PLAN,BASE,swapped),
        "downgraded":compare(PLAN,BASE,downgraded),
        "slow":compare(PLAN,BASE,slow),
        "added":compare(PLAN,BASE,added),
        "missing":compare(PLAN,BASE,BASE[1:]),
        "missing_with_added":compare(PLAN,BASE,swapped[1:]),
        "lost_and_unrelated_missing":compare(PLAN,BASE,swapped[:-1]),
        "unit_mismatch":compare(PLAN,BASE,BASE,rmeta=(*META[:2],"us",*META[3:])),
    }


class Tests(unittest.TestCase):
    def test_fixed(self):
        r=report()
        self.assertEqual(r["swapped"]["baseline_summary"],r["swapped"]["candidate_summary"])
        self.assertEqual(r["swapped"]["lost"],["A1"])
        self.assertEqual(r["swapped"]["added"],["A2"])
        self.assertEqual(r["downgraded"]["quality_changed"],["A1"])
        self.assertNotIn("A1",r["downgraded"]["paired_delay_delta"])
        self.assertEqual(r["slow"]["slow"],["A1"])
        self.assertEqual(r["slow"]["candidate_late"],["A1"])
        self.assertEqual(r["added"]["added"],["B2"])
        self.assertEqual(r["missing"]["verdict"],"UNKNOWN")
        self.assertEqual(r["missing_with_added"]["verdict"],"UNKNOWN")
        self.assertEqual(r["lost_and_unrelated_missing"]["verdict"],"REGRESSION")
        self.assertEqual(r["unit_mismatch"]["verdict"],"INCOMPARABLE_CONTRACT")
        self.assertEqual(r["faster"]["paired_delay_delta"],{"A1":-1,"B1":-1})

    def test_identity_grid(self):
        plan=PLAN[:3]
        keys={p.key for p in plan}
        sets=[{p.key for p,bit in zip(plan,bits) if bit} for bits in product((0,1),repeat=3)]
        for a,b in product(sets,repeat=2):
            def build(kept):
                return tuple(Row(key,"complete","full",1) if key in kept else Row(key,"reject",None,None)
                             for key in sorted(keys))
            r=compare(plan,build(a),build(b))
            self.assertEqual(set(r["lost"]),a-b)
            self.assertEqual(set(r["added"]),b-a)
            self.assertEqual(set(r["paired_delay_delta"]),a & b)

    def test_order_and_threshold(self):
        for order in permutations(BASE):
            self.assertEqual(compare(PLAN,BASE,order),compare(PLAN,BASE,BASE))
        just=(replace(BASE[0],delay=6),*BASE[1:])
        self.assertEqual(compare(PLAN,BASE,just)["verdict"],"MATCHED_CONTRACT")
        x=(replace(BASE[0],delay=7),*BASE[1:])
        self.assertEqual(compare(PLAN,BASE,x)["verdict"],"REGRESSION")

    def test_invalid_and_scope(self):
        for rows in (BASE+BASE,BASE+(Row("foreign","reject",None,None),),
                     (replace(BASE[0],delay=True),*BASE[1:])):
            with self.assertRaises(ValueError):
                compare(PLAN,BASE,rows)
        self.assertEqual(compare((),(),())["verdict"],"UNKNOWN")


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main(verbosity=2)
