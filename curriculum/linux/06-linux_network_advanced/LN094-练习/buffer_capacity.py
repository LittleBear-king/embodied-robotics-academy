"""Tiny synthetic FIFO ledger. No files, interfaces, storage writes, or real traffic."""
from dataclasses import dataclass
from itertools import product
import json
import sys
import unittest


@dataclass(frozen=True)
class Row:
    key: str
    role: str
    tick: int
    size: int


def validate(rows, cap, budgets):
    ints=(cap,*budgets)
    seen=set()
    if not budgets or any(type(v) is not int or v<0 for v in ints):
        raise ValueError("invalid capacity or budget")
    for r in rows:
        if (type(r.key) is not str or not r.key or r.key in seen or r.role not in ("A","B") or
            type(r.tick) is not int or not 0<=r.tick<len(budgets) or type(r.size) is not int or r.size<1):
            raise ValueError("invalid arrival")
        seen.add(r.key)


def ledger(rows, cap, budgets):
    validate(rows,cap,budgets)
    q=[]
    occ=0
    events={}
    ticks=[]
    for t,budget in enumerate(budgets):
        incoming=sorted((r for r in rows if r.tick==t),key=lambda r:r.key)
        accepted=rejected=drained=0
        for r in incoming:
            if r.size>cap:
                events[r.key]={"state":"too_large","finish":None}
                rejected+=r.size
            elif occ+r.size>cap:
                events[r.key]={"state":"full","finish":None}
                rejected+=r.size
            else:
                q.append(r)
                occ+=r.size
                accepted+=r.size
                events[r.key]={"state":"pending","finish":None}
        peak=occ
        remaining=budget
        while q and q[0].size<=remaining:
            r=q.pop(0)
            remaining-=r.size
            drained+=r.size
            occ-=r.size
            events[r.key]={"state":"handed_off","finish":t+1}
        ticks.append({"pre_drain":peak,"end":occ,"admit":accepted,"reject":rejected,
                      "drain":drained,"unused_budget":remaining})
    return events,ticks


def byte_oracle(rows, cap, budgets):
    ring=[]
    state={}
    for t,b in enumerate(budgets):
        for r in sorted(rows,key=lambda r:r.key):
            if r.tick!=t:
                continue
            cells=[r.key]*r.size
            if len(cells)>cap:
                state[r.key]={"state":"too_large","finish":None}
            elif len(ring+cells)>cap:
                state[r.key]={"state":"full","finish":None}
            else:
                ring+=cells
                state[r.key]={"state":"pending","finish":None}
        # The byte removed at the cut must belong to a complete contiguous record.
        k=min(b,len(ring))
        while 0<k<len(ring) and ring[k-1]==ring[k]:
            k-=1
        for key in set(ring[:k]):
            state[key]={"state":"handed_off","finish":t+1}
        ring=ring[k:]
    return state,len(ring)


def audit(rows, cap, budgets):
    events,ticks=ledger(rows,cap,budgets)
    groups={}
    for group in ("A","B","ALL"):
        sub=[r for r in rows if group=="ALL" or r.role==group]
        groups[group]={s:sum(events[r.key]["state"]==s for r in sub)
                       for s in ("handed_off","pending","full","too_large")}
        groups[group]["incoming"]=len(sub)
        groups[group]["max_observed_response"]=max((events[r.key]["finish"]-r.tick for r in sub
            if events[r.key]["state"]=="handed_off"),default=None)
    return {"groups":groups,"events":events,"ticks":ticks,"max_pre_drain":max(x["pre_drain"] for x in ticks)}


def report():
    specs=(("01","A",3),("02","A",3),("03","B",2),("04","B",2))
    smooth=tuple(Row(k,g,t,n) for t,(k,g,n) in enumerate(specs))
    burst=tuple(Row(k,g,0,n) for k,g,n in specs)
    b_first=(Row("03","A",0,3),Row("04","A",0,3),Row("01","B",0,2),Row("02","B",0,2))
    stalled=(Row("01","A",0,4),Row("02","B",0,2),Row("03","B",0,7))
    return {"smooth":audit(smooth,6,(3,3,3,3)), "burst":audit(burst,6,(3,3,3,3)),
            "burst_B_first":audit(b_first,6,(3,3,3,3)), "budget_pause":audit(smooth,6,(0,3,3,3)),
            "head_block":audit(stalled,6,(3,3,3,3))}


class Tests(unittest.TestCase):
    def test_fixed(self):
        p=report()
        self.assertEqual([p[k]["groups"]["ALL"]["handed_off"] for k in
            ("smooth","burst","burst_B_first","budget_pause","head_block")],[4,2,2,3,0])
        self.assertEqual(p["burst"]["groups"]["B"]["full"],2)
        self.assertEqual(p["burst_B_first"]["groups"]["A"]["full"],2)
        self.assertEqual(p["budget_pause"]["groups"]["B"]["pending"],1)
        self.assertEqual(p["head_block"]["groups"]["B"]["too_large"],1)

    def test_grid_and_byte_conservation(self):
        for specs,cap,budgets in product(product(product(range(2),range(1,4)),repeat=3),range(5),
                                        ((0,0),(1,2),(3,1),(4,4))):
            rows=tuple(Row(str(i),"A" if i<2 else "B",t,n) for i,(t,n) in enumerate(specs))
            events,ticks=ledger(rows,cap,budgets)
            ref,end=byte_oracle(rows,cap,budgets)
            self.assertEqual(events,ref)
            self.assertEqual(ticks[-1]["end"],end)
            self.assertEqual(ledger(rows[::-1],cap,budgets),(events,ticks))
            prior=0
            for t,x in enumerate(ticks):
                self.assertEqual(x["admit"]+x["reject"],sum(r.size for r in rows if r.tick==t))
                self.assertEqual(x["pre_drain"],prior+x["admit"])
                self.assertEqual(x["end"],x["pre_drain"]-x["drain"])
                self.assertLessEqual(x["pre_drain"],cap)
                self.assertEqual(x["unused_budget"]+x["drain"],budgets[t])
                prior=x["end"]

    def test_input(self):
        r=Row("one","A",0,1)
        for rows,cap,b in (((r,r),1,(1,)),((Row("x","A",0,True),),1,(1,)),
                           ((Row("x","A",1,1),),1,(1,)),((r,),True,(1,)),((r,),0,())):
            with self.assertRaises(ValueError):
                ledger(rows,cap,b)


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main(verbosity=2)
