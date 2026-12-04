"""Synthetic cost planner: models only; never executes jobs or touches caches."""
from dataclasses import dataclass
from itertools import combinations, product
import json
import sys
import unittest

NEEDS={"source","timing","recovery"}
SETUP={"A":(3,4,1),"B":(5,5,1)}
LOCK={"A":"prepare-A/1","B":"prepare-B/3"}


@dataclass(frozen=True)
class Job:
    key: str
    prep: str
    cost: tuple
    covers: frozenset
    eligible: bool = True


JOBS=(
    Job("source","A",(1,2,1),frozenset({"source"})),
    Job("timing","A",(4,5,2),frozenset({"timing"})),
    Job("recovery","A",(3,3,2),frozenset({"recovery"})),
    Job("bundle","B",(3,7,2),frozenset({"timing","recovery"})),
    Job("full","B",(6,10,5),frozenset(NEEDS)),
    Job("proxy","A",(1,1,0),frozenset(NEEDS),False),
)


def sum_vec(vectors):
    return tuple(sum(v[i] for v in vectors) for i in range(3))


def evaluate(group, warm):
    names=tuple(sorted(j.key for j in group))
    covers=set().union(*(j.covers for j in group))
    setup={j.prep for j in group}-warm
    cost=sum_vec([j.cost for j in group]+[SETUP[k] for k in setup])
    return names,covers,setup,cost


def plan(budget, cached):
    if len(budget)!=3 or any(type(x) is not int or x<0 for x in budget):
        raise ValueError("invalid planned limits")
    if set(cached)-set(SETUP):
        raise ValueError("unknown preparation key")
    warm={key for key,value in cached.items() if value==LOCK[key]}
    legit=[j for j in JOBS if j.eligible]
    feasible=[]
    for n in range(len(legit)+1):
        for group in combinations(legit,n):
            names,covers,setup,cost=evaluate(group,warm)
            if covers>=NEEDS and all(c<=m for c,m in zip(cost,budget)):
                feasible.append((cost,names,tuple(sorted(setup))))
    if feasible:
        cost,names,setup=min(feasible)
        return {"verdict":"PLAN_COVERS_ALL","jobs":names,"cost":cost,"setup_rebuild":setup,
                "cache_matches":tuple(sorted(warm)),"executed":False}
    return {"verdict":"NO_FULL_PLAN_WITHIN_LIMITS","jobs":(),"cost":None,"setup_rebuild":(),
            "cache_matches":tuple(sorted(warm)),"executed":False}


def report():
    return {name:plan(limits,cached) for name,limits,cached in (
        ("standard",(12,15,6),{}),
        ("tight_review",(13,20,5),{}),
        ("limited_cold",(10,13,4),{}),
        ("limited_matching_cache",(10,13,4),{"B":"prepare-B/3"}),
        ("limited_stale_cache",(10,13,4),{"B":"prepare-B/2"}),
    )}


class Tests(unittest.TestCase):
    def test_fixed(self):
        p=report()
        self.assertEqual(p["standard"]["jobs"],("recovery","source","timing"))
        self.assertEqual(p["standard"]["cost"],(11,14,6))
        self.assertEqual(p["tight_review"]["jobs"],("bundle","source"))
        self.assertEqual(p["tight_review"]["cost"],(12,18,5))
        self.assertEqual(p["limited_cold"]["verdict"],"NO_FULL_PLAN_WITHIN_LIMITS")
        self.assertEqual(p["limited_stale_cache"],p["limited_cold"])
        self.assertEqual(p["limited_matching_cache"]["cost"],(7,13,4))
        self.assertTrue(all(d["executed"] is False for d in p.values()))

    def test_independent_selection_grid(self):
        # Manually derived nondominated offers, versus generic subset enumeration.
        cold=(((11,14,6),("recovery","source","timing")),
              ((12,18,5),("bundle","source")))
        warm=(((6,10,5),("full",)),((7,13,4),("bundle","source")))
        for wall,cpu,review,has in product(range(6,14),range(9,20),range(3,8),range(2)):
            budget=(wall,cpu,review)
            ref=[(cost,keys) for cost,keys in (warm if has else cold)
                 if all(c<=m for c,m in zip(cost,budget))]
            result=plan(budget,{"B":"prepare-B/3"} if has else {})
            if ref:
                self.assertEqual((result["cost"],result["jobs"]),min(ref))
            else:
                self.assertIsNone(result["cost"])

    def test_shared_setup_and_approval(self):
        a,b,c=JOBS[:3]
        names,covers,setup,cost=evaluate((a,b,c),set())
        self.assertEqual(setup,{"A"})
        self.assertEqual(cost,(11,14,6))
        self.assertFalse(JOBS[-1].eligible)
        self.assertNotIn("proxy",plan((30,30,30),{})["jobs"])

    def test_invalid_limits(self):
        for cap in ((1,2),(5,-1,2),(True,2,3)):
            with self.assertRaises(ValueError):
                plan(cap,{})
        with self.assertRaises(ValueError):
            plan((1,2,3),{"foreign":"wrong"})


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main(verbosity=2)
