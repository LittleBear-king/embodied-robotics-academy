from itertools import product
import unittest
from model import admit, fixture

def oracle(f):
    n=len(f["tasks"])
    pool=[]
    for code in range(2**n):
        xs=[x for bit,x in enumerate(f["tasks"]) if code & (1<<bit)]
        span=[sum(x["mem"] for x in xs if t in range(x["begin"],x["end"]))
              for t in range(f["horizon"])]
        c=sum(x["cpu"] for x in xs)
        if c<=f["cpu"] and max(span,default=0)<=f["mem"]:
            pool.append((xs,c,max(span,default=0)))
    for choose in (lambda p:sum(x["critical"] for x in p[0]),lambda p:len(p[0]),lambda p:-p[1]):
        high=max(map(choose,pool))
        pool=[p for p in pool if choose(p)==high]
    a,b,c=min(pool,key=lambda p:sorted(x["id"] for x in p[0]))
    return sorted(x["id"] for x in a),b,c

class BudgetChecks(unittest.TestCase):
    def setUp(self):
        self.f=fixture()

    def test_reference(self):
        a,b=admit(self.f),admit(self.f|dict(mem=11))
        self.assertEqual((a["kept"],a["cpu"],a["peak"],a["critical_coverage"]),(["A","C"],6,5,[1,2]))
        self.assertEqual((b["kept"],b["cpu"],b["peak"],b["critical_coverage"]),(["A","C","D"],8,11,[2,2]))
        self.assertFalse(a["runtime_verified"] or b["runtime_verified"])

    def test_independent_grid(self):
        for cpu,mem,mask in product(range(11),range(14),range(16)):
            f=self.f|dict(cpu=cpu,mem=mem,tasks=[x for i,x in enumerate(self.f["tasks"]) if mask & (1<<i)])
            a=admit(f)
            self.assertEqual((a["kept"],a["cpu"],a["peak"]),oracle(f))

    def test_same_tick_release_then_use(self):
        f=self.f|dict(cpu=6,mem=5,tasks=[self.f["tasks"][i] for i in (0,2)])
        self.assertEqual(admit(f)["kept"],["A","C"])

    def test_only_one_budget_is_not_enough(self):
        self.assertEqual(admit(self.f|dict(cpu=100))["critical_coverage"],[1,2])
        self.assertEqual(admit(self.f|dict(mem=100,cpu=5))["critical_coverage"],[1,2])

    def test_empty_and_deterministic(self):
        self.assertEqual(admit(self.f|dict(tasks=[]))["label"],"no-critical-request")
        self.assertEqual(admit(self.f|dict(cpu=0))["label"],"no-critical-plan")
        self.assertEqual(admit(self.f),admit(self.f|dict(tasks=list(reversed(self.f["tasks"])))))

    def test_refuse_bad_inputs(self):
        x=self.f["tasks"][0]
        for bad in (x|dict(begin=3),x|dict(end=7),x|dict(cpu=True),x|dict(critical=1)):
            with self.assertRaises(ValueError):
                admit(self.f|dict(tasks=[bad]))
        with self.assertRaises(ValueError):
            admit(self.f|dict(tasks=[x,x]))
