from itertools import combinations, product
from unittest import TestCase
from paper_sampling import FULL,OA,RESTRICTED,TARGET,Attempt,audit

def independent(a):
    # Enumerate target slots, then look for a witness row for each slot separately.
    result=[]
    for k in range(1,5):
        total=0
        for axes in combinations((0,1,2,3),k):
            for values in product((0,1,2),repeat=k):
                found=False
                for cell in a:
                    if all(cell[i]==v for i,v in zip(axes,values)):
                        found=True
                        break
                total+=found
        result.append(total)
    return tuple(result)

class Sampling(TestCase):
    def test_exact_construction(self):
        a=audit(FULL,OA,())
        self.assertEqual(a.goal,(12,54,108,81))
        self.assertEqual(a.planned,(12,54,36,9))
        self.assertEqual(a.target_state,'not_planned')
        b=audit(FULL,OA|{TARGET},())
        self.assertEqual(b.planned,(12,54,39,10))
        narrowed=audit(RESTRICTED,OA&RESTRICTED,())
        self.assertEqual(narrowed.goal,(12,54,107,78))
        self.assertEqual(narrowed.planned,(12,48,32,8))
        self.assertEqual(audit(RESTRICTED,(OA&RESTRICTED)|{TARGET},()).planned[1],49)

    def test_attempt_and_judgment_are_not_same(self):
        plan=OA|{TARGET}
        near=tuple(Attempt(str(i),cell,'pass') for i,cell in enumerate(sorted(OA)))
        one=near+(Attempt('target-a',TARGET,'unknown'),)
        report=audit(FULL,plan,one)
        self.assertEqual((report.planned[3],report.attempted[3],report.judged[3],
                          report.unknown_runs,report.target_state),(10,10,9,1,'attempted_unproved'))
        report2=audit(FULL,plan,one+(Attempt('target-b',TARGET,'fail'),))
        self.assertEqual((report2.judged[3],report2.runs,report2.target_state),(10,11,'judged'))
        self.assertEqual(audit(RESTRICTED,OA&RESTRICTED,(),(2,0,2,2)).target_state,'infeasible')
        with self.assertRaises(ValueError): audit(RESTRICTED,OA,())
        with self.assertRaises(ValueError): audit(FULL,OA,(Attempt('absent',TARGET,'pass'),))
        with self.assertRaises(ValueError): audit(FULL,OA,(near[0],near[0]))
        with self.assertRaises(ValueError): audit(FULL,{(True,2,0,0)},())

    def test_independent_slot_search(self):
        ordered=tuple(sorted(OA))
        n=0
        for included in product((False,True),repeat=9):
            trial=tuple(x for x,yes in zip(ordered,included) if yes)
            rows=tuple(Attempt(str(i),x,'unknown' if i%2 else 'fail') for i,x in enumerate(trial))
            out=audit(FULL,OA,rows)
            self.assertEqual(out.attempted,independent(trial))
            self.assertEqual(out.judged,independent(trial[::2]))
            n+=1
        self.assertEqual(n,512)
