from copy import deepcopy
from itertools import permutations, product
from unittest import TestCase
from model import assess, load


def keys(axes, signs):
    return [('+' if s == 1 else '-')+'xyz'[y] for y,s in zip(axes,signs)]


def source_vector(axes, signs, target, magnitude):
    return [s*magnitude if y==target else 0 for y,s in zip(axes,signs)]


class Audit(TestCase):
    def test_fixed(self):
        for case in load():
            self.assertEqual(assess(case), dict(status='consistent',force_ok=True,
                axes_ok=[True]*3,force_B=(0,0,10),rates_B=((1,0,0),(0,1,0),(0,0,1))))

    def test_failures(self):
        case = load()[0]
        result = assess(dict(case, columns=['+y','-x','+z']))
        self.assertEqual((result['force_ok'], result['axes_ok']), (True,[False,False,True]))
        for cols in (['+x','-y','+z'],['+x','+x','+z'],['+x','+y','up']):
            self.assertEqual(assess(dict(case, columns=cols)), {'status':'not_rigid_rotation'})
        back=assess(dict(case,force=[0,0,-10]))
        self.assertEqual((back['force_ok'],back['axes_ok']), (False,[True]*3))
        self.assertEqual(assess(dict(case,rates=case['rates'][:2])), {'status':'incomplete'})
        self.assertEqual(assess(dict(case,meaning='gravity_removed')), {'status':'semantic_mismatch'})
        permuted=deepcopy(case)
        permuted['rates'][0],permuted['rates'][1]=permuted['rates'][1],permuted['rates'][0]
        self.assertEqual(assess(permuted)['axes_ok'],[False,False,True])

    def test_independent_parity_oracle(self):
        base=load()[0]
        proper, pass_force, pass_all = 0, 0, 0
        for perm in permutations(range(3)):
            inv = sum(perm[i]>perm[j] for i in range(3) for j in range(i+1,3))
            for signs in product((-1,1),repeat=3):
                cols=keys(perm,signs)
                outcome=assess(dict(base,columns=cols))
                expected_proper=((-1)**inv)*signs[0]*signs[1]*signs[2]==1
                self.assertEqual(outcome['status']!='not_rigid_rotation',expected_proper)
                if expected_proper:
                    proper+=1
                    pass_force+=outcome['force_ok']
                    pass_all+=outcome['status']=='consistent'
                    self.assertEqual(assess(dict(base,columns=cols,
                        force=source_vector(perm,signs,2,10),
                        rates=[source_vector(perm,signs,j,1) for j in range(3)]
                    ))['status'],'consistent')
        self.assertEqual((proper,pass_force,pass_all),(24,4,1))
