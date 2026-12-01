"""Exact synthetic gauge errors: fixed bias, level slope, time drift."""
from fractions import Fraction as Q
from itertools import product
import unittest


P = (Q(3,10),Q(1,20),Q(-1,50))
CENTER = 10
LEVEL = (8,10,12)
TIME = (-2,0,2)
FIX = tuple(product(LEVEL,TIME))
HOLD = ((9,1),(13,3),(10,4))
HOLD_E = (Q(23,100),Q(39,100),Q(22,100))


def tag(ref,t,center=CENTER):
    return 1,Q(ref-center),Q(t)


def dot(x,y):
    return sum(a*b for a,b in zip(x,y))


def records(grid,coeff=P,interaction=0):
    return tuple((ref,t,Q(ref)+dot(tag(ref,t),coeff)+interaction*(ref-CENTER)*t)
                 for ref,t in grid)


def normal(samples,center=CENTER):
    rows=tuple(tag(ref,t,center) for ref,t,y in samples)
    e=tuple(Q(y)-Q(ref) for ref,t,y in samples)
    columns=tuple(zip(*rows))
    return tuple(tuple(dot(a,b) for b in columns) for a in columns),tuple(dot(a,e) for a in columns)


def solve(samples,center=CENTER):
    h,g=normal(samples,center)
    a=[[Q(z) for z in row]+[Q(v)] for row,v in zip(h,g)]
    for i in range(3):
        j=next((j for j in range(i,3) if a[j][i]),None)
        if j is None:
            raise ValueError("not identifiable in this design")
        a[i],a[j]=a[j],a[i]
        piv=a[i][i]
        a[i]=[v/piv for v in a[i]]
        for j in range(3):
            if j!=i:
                s=a[j][i]
                a[j]=[v-s*w for v,w in zip(a[j],a[i])]
    return tuple(row[-1] for row in a)


def errors(rows):
    return tuple(y-ref for ref,t,y in rows)


def predict(grid, coeff, center=CENTER):
    return tuple(dot(tag(ref,t,center),coeff) for ref,t in grid)


class Lab(unittest.TestCase):
    def test_balanced_separates_three_effects(self):
        s=records(FIX)
        self.assertEqual(normal(s),(((9,0,0),(0,24,0),(0,0,24)),
                                    (Q(27,10),Q(6,5),Q(-12,25))))
        self.assertEqual(solve(s),P)
        self.assertEqual(errors(records(HOLD)),HOLD_E)
        self.assertEqual(predict(HOLD,solve(s)),HOLD_E)

    def test_pure_effects_have_distinct_signatures(self):
        for coeff in ((Q(3,10),0,0),(0,Q(1,20),0),(0,0,Q(-1,50))):
            self.assertEqual(solve(records(FIX,coeff)),coeff)
        self.assertEqual(predict(((10,-2),(10,2)),P),(Q(34,100),Q(26,100)))
        self.assertEqual(predict(((8,0),(12,0)),P),(Q(20,100),Q(40,100)))

    def test_recenter_changes_intercept_not_prediction(self):
        c=12
        b=solve(records(FIX),c)
        self.assertEqual(b,(Q(2,5),P[1],P[2]))
        self.assertEqual(predict(HOLD,b,c),HOLD_E)

    def test_confounding_exactly_hides_individual_effects(self):
        g=((8,-2),(10,0),(12,2))
        p2=(P[0],Q(9,100),Q(-6,100))
        self.assertEqual(predict(g,P),predict(g,p2))
        self.assertNotEqual(predict(HOLD,P),predict(HOLD,p2))
        with self.assertRaisesRegex(ValueError,"not identifiable"):
            solve(records(g))

    def test_unmodelled_interaction_can_survive_unchanged_coefficients(self):
        fit=solve(records(FIX,interaction=Q(1,100)))
        self.assertEqual(fit,P)
        e=errors(records(FIX,interaction=Q(1,100)))
        de=tuple(x-y for x,y in zip(e,predict(FIX,fit)))
        self.assertEqual(de[0],Q(1,25))
        self.assertEqual(sum(x*x for x in de),Q(4,625))
        self.assertNotEqual(errors(records(HOLD,interaction=Q(1,100))),
                            predict(HOLD,fit))

    def test_unit_rescale_keeps_slope_but_not_length_drift(self):
        factor=1000
        rows=tuple((factor*ref,t,factor*y) for ref,t,y in records(FIX))
        b=solve(rows,center=CENTER*factor)
        self.assertEqual(b,(P[0]*factor,P[1],P[2]*factor))
        self.assertEqual(predict(tuple((r*factor,t) for r,t in HOLD),b,CENTER*factor),
                         tuple(factor*e for e in HOLD_E))


if __name__=="__main__":
    print("synthetic coefficient",solve(records(FIX)),
          "held-out error predictions",predict(HOLD,solve(records(FIX))),flush=True)
    unittest.main(verbosity=2)
