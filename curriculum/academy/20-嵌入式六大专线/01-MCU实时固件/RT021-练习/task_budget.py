"""Fixed-priority paper scheduler. No clocks, files, devices, or real tasks."""
from dataclasses import dataclass, replace
from itertools import product
import json
import sys
import unittest


@dataclass(frozen=True)
class Task:
    key: str
    arrival: int
    first: int
    block: int
    last: int
    priority: int
    deadline: int


def plan_check(tasks):
    seen=set()
    for x in tasks:
        nums=(x.arrival,x.first,x.block,x.last,x.priority,x.deadline)
        if (type(x.key) is not str or not x.key or x.key in seen or
            any(type(v) is not int or v<0 for v in nums) or min(x.first,x.last)<1):
            raise ValueError("invalid task")
        seen.add(x.key)


def trace(tasks):
    plan_check(tasks)
    rem={x.key:[x.first,x.last] for x in tasks}
    unblock={}
    end={}
    horizon=max((x.arrival for x in tasks),default=0)+sum(x.first+x.block+x.last for x in tasks)
    slots=[]
    for time in range(horizon):
        eligible=[x for x in tasks if x.key not in end and x.arrival<=time
                 and (x.key not in unblock or unblock[x.key]<=time)]
        if not eligible:
            slots.append(None)
        else:
            x=min(eligible,key=lambda x:(x.priority,x.arrival,x.key))
            slots.append(x.key)
            b=rem[x.key]
            if b[0]:
                b[0]-=1
                if b[0]==0:
                    unblock[x.key]=time+1+x.block
            else:
                b[1]-=1
                if b[1]==0:
                    end[x.key]=time+1
        if len(end)==len(tasks):
            return slots
    if not tasks:
        return []
    raise AssertionError("incomplete at proven finite bound")


def classify(tasks, slots):
    """Independent slot projection and fixed-priority witness validation."""
    by={x.key:x for x in tasks}
    index={k:[] for k in by}
    for t,k in enumerate(slots):
        if k not in (None,*by):
            raise ValueError("unrecognized running label")
        if k is not None:
            index[k].append(t)
    result={}
    for key,s in index.items():
        x=by[key]
        if len(s)!=x.first+x.last or s[0]<x.arrival:
            raise ValueError("invalid executed work")
        f=s[x.first-1]+1
        u=f+x.block
        done=s[-1]+1
        if any(f<=t<u for t in s):
            raise ValueError("ran while blocked")
        picked=set(s)
        counts={label:0 for label in ("cpu","blocked","ready")}
        for t in range(x.arrival,done):
            label="cpu" if t in picked else "blocked" if f<=t<u else "ready"
            counts[label]+=1
        counts.update({"finish":done,"response":done-x.arrival,"deadline":x.deadline,
                       "meets":done-x.arrival<=x.deadline,"unblock":u})
        result[key]=counts
    for time,k in enumerate(slots):
        legal=[x for x in tasks if x.arrival<=time<result[x.key]["finish"]
               and not (result[x.key]["unblock"]-x.block<=time<result[x.key]["unblock"])]
        wanted=min(legal,key=lambda x:(x.priority,x.arrival,x.key)).key if legal else None
        if k!=wanted:
            raise ValueError("priority witness mismatch")
    return result


EX=(Task("A",0,1,3,2,0,5),Task("B",0,2,1,1,1,8),Task("C",1,1,2,1,2,7))


def pack(ts):
    ss=trace(ts)
    return {"slots":ss,"by_task":classify(ts,ss),"platform_busy":sum(s is not None for s in ss),
            "platform_idle":sum(s is None for s in ss)}


def report():
    return {"fixed":pack(EX),"C_highest":pack(tuple(replace(x,priority=0 if x.key=="C"
                else x.priority+1) for x in EX)),
            "isolated_A":pack(EX[:1])}


class Tests(unittest.TestCase):
    def test_fixed(self):
        v=report()
        r=v["fixed"]
        self.assertEqual(r["slots"],list("ABBC AABC".replace(" ","")))
        self.assertEqual([(p["cpu"],p["blocked"],p["ready"],p["response"],p["meets"])
            for p in r["by_task"].values()],[(3,3,0,6,False),(3,1,3,7,True),(2,2,3,7,True)])
        self.assertEqual(v["C_highest"]["slots"],list("ACBBCAAB"))
        self.assertEqual(v["isolated_A"]["platform_idle"],3)
        self.assertEqual(r["platform_idle"],0)

    def test_small_grid(self):
        variants=tuple(product(range(2),range(1,3),range(3),range(1,3)))
        for x,y,swap in product(variants,variants,range(2)):
            tasks=(Task("a",*x,swap,8),Task("b",*y,1-swap,8))
            slots=trace(tasks)
            check=classify(tasks,slots)
            self.assertEqual(trace(tasks[::-1]),slots)
            for t in tasks:
                k=check[t.key]
                self.assertEqual(k["response"],k["cpu"]+k["blocked"]+k["ready"])
                self.assertEqual(k["cpu"],t.first+t.last)
                self.assertEqual(k["blocked"],t.block)
            self.assertEqual(sum(v is not None for v in slots),sum(x.first+x.last for x in tasks))

    def test_nonwork_and_malformed(self):
        for xs in ((replace(EX[0],block=-1),),(replace(EX[0],first=0),),(EX[0],EX[0]),
                    (replace(EX[0],priority=True),)):
            with self.assertRaises(ValueError):
                trace(xs)
        r=trace(EX)
        for forged in (["B","A",*r[2:]], ["A","X",*r[2:]], ["A",None,*r[2:]]):
            with self.assertRaises(ValueError):
                classify(EX,forged)


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main(verbosity=2)
