"""Paper constrained-deadline model. No clocks, processes, devices, or real I/O."""
from dataclasses import dataclass, replace
from fractions import Fraction
from itertools import product
import json
import sys
import unittest


@dataclass(frozen=True)
class Task:
    key: str
    c: int
    d: int
    t: int


def validate(tasks):
    names=set()
    for j in tasks:
        if (type(j.key) is not str or not j.key or j.key in names or
            any(type(x) is not int or x<1 for x in (j.c,j.d,j.t)) or j.d>j.t):
            raise ValueError("out of constrained-deadline domain")
        names.add(j.key)


def analyze(task, higher):
    validate((*higher,task))
    w=task.c
    steps=[]
    while w<=task.d:
        counts={h.key:(w+h.t-1)//h.t for h in higher}
        nxt=task.c+sum(counts[h.key]*h.c for h in higher)
        steps.append({"window":w,"hp_jobs":counts,"demand":nxt})
        if nxt==w:
            return {"D":task.d,"T":task.t,"C":task.c,"bound":w,"verdict":"MET","steps":steps}
        w=nxt
    return {"D":task.d,"T":task.t,"C":task.c,"bound":None,"crossing":w,"verdict":"MISS","steps":steps}


def reference(task, higher, stop):
    # A literal per-release queue, without using ceil() or any demand recurrence.
    todo=[]
    timeline=[]
    for tick in range(stop):
        for j,x in enumerate(higher):
            if tick%x.t==0:
                todo.append([j,tick,x.c])
        if tick==0:
            todo.append([len(higher),tick,task.c])
        row=min(todo,key=lambda x:(x[0],x[1]))
        timeline.append(((*higher,task)[row[0]].key,row[1]))
        row[2]-=1
        if row[2]==0:
            todo.remove(row)
            if row[0]==len(higher):
                return tick+1,timeline
    return None,timeline


def proof_table(tasks, policy):
    validate(tasks)
    if policy not in ("period","deadline"):
        raise ValueError("unknown priority rule")
    order=sorted(tasks,key=lambda j:((j.t if policy=="period" else j.d),j.key))
    rows={}
    for k,j in enumerate(order):
        top=tuple(order[:k])
        r=analyze(j,top)
        w,slots=reference(j,top,j.d)
        rows[j.key]={**r,"reference_finish_by_D":w,"reference_timeline":slots}
    return {"policy":policy,"order":[j.key for j in order],
            "long_term_utilization":str(sum(Fraction(j.c,j.t) for j in tasks)),
            "rows":rows,"passes":all(s["verdict"]=="MET" for s in rows.values())}


A=Task("A",1,4,4)
B=Task("B",2,5,5)
C=Task("C",3,12,12)
PAIRS=(Task("a",2,5,5),Task("b",2,2,8))
T_NOT_D=(Task("h",1,1,5),Task("z",2,3,10))


def report():
    return {
      "implicit":proof_table((A,B,C),"period"),
      "constrained_same_period":proof_table((A,B,replace(C,d=9)),"period"),
      "by_period":proof_table(PAIRS,"period"),"by_deadline":proof_table(PAIRS,"deadline"),
      "interferer_uses_period":proof_table(T_NOT_D,"period"),
    }


class Tests(unittest.TestCase):
    def test_fixed_cases(self):
        r=report()
        before,after=r["implicit"],r["constrained_same_period"]
        self.assertEqual(before["long_term_utilization"],"9/10")
        self.assertEqual(after["long_term_utilization"],before["long_term_utilization"])
        self.assertEqual(before["rows"]["C"]["bound"],10)
        self.assertEqual(after["rows"]["C"]["crossing"],10)
        self.assertEqual([x["window"] for x in after["rows"]["C"]["steps"]],[3,6,9])
        self.assertFalse(r["by_period"]["passes"])
        self.assertTrue(r["by_deadline"]["passes"])
        self.assertEqual(r["by_deadline"]["rows"]["a"]["bound"],4)
        z=r["interferer_uses_period"]["rows"]["z"]
        self.assertEqual(z["bound"],3)
        self.assertEqual([x["hp_jobs"]["h"] for x in z["steps"]],[1,1])

    def test_constrained_grid(self):
        configs=tuple((c,d,t) for t in range(2,5) for d in range(1,t+1) for c in range(1,4))
        for a,b,k in product(configs,configs,((1,2,5),(2,3,6),(3,4,6))):
            j=Task("x",*k)
            hp=(Task("A",*a),Task("B",*b))
            r=analyze(j,hp)
            actual,_=reference(j,hp,j.d)
            self.assertEqual(r["bound"],actual)
            self.assertEqual(r["verdict"]=="MET",actual is not None)

    def test_guard_and_boundary(self):
        for j in (Task("x",1,3,2),Task("x",1,True,2),Task("x",0,1,2)):
            with self.assertRaises(ValueError):
                analyze(j,())
        self.assertEqual(analyze(Task("x",3,2,5),())["steps"],[])
        z=Task("x",3,4,8)
        hp=(Task("h",1,2,4),)
        self.assertEqual(analyze(z,hp)["bound"],4)
        self.assertEqual(reference(z,hp,4)[0],4)


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main(verbosity=2)
