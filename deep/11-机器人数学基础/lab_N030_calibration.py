"""Two-output synthetic calibration. Exact rationals, no devices or I/O."""
from fractions import Fraction as Q
from itertools import product
import unittest


FACT = tuple(product((-1,1), repeat=2))
BETA = ((10,-1),(2,4),(-3,1))
HOLD = ((0,0),(Q(1,2),2),(-2,Q(1,2)))
YH = ((10,-1),(5,3),(Q(9,2),Q(-17,2)))


def design(rows, with_v=True):
    return tuple((1,Q(u),Q(v)) if with_v else (1,Q(u)) for u,v in rows)


def target(rows):
    return tuple((10+2*u-3*v,-1+4*u+v) for u,v in rows)


def mm(a,b):
    if not a or not b or len(a[0])!=len(b):
        raise ValueError("incompatible shapes")
    return tuple(tuple(sum(i*j for i,j in zip(row,col)) for col in zip(*b)) for row in a)


def rank(a):
    t = [[Q(x) for x in row] for row in a]
    k=0
    for j in range(len(t[0])):
        pivot=next((r for r in range(k,len(t)) if t[r][j]),None)
        if pivot is None:
            continue
        t[k],t[pivot]=t[pivot],t[k]
        for r in range(k+1,len(t)):
            rate=t[r][j]/t[k][j]
            t[r]=[x-rate*y for x,y in zip(t[r],t[k])]
        k+=1
    return k


def fit(a,y):
    if len(a)!=len(y):
        raise ValueError("one target per design row")
    at=tuple(zip(*a))
    g,c=mm(at,a),mm(at,y)
    rows=[[Q(v) for v in x+z] for x,z in zip(g,c)]
    n=len(g)
    for j in range(n):
        i=next((i for i in range(j,n) if rows[i][j]),None)
        if i is None:
            raise ValueError("not uniquely identifiable")
        rows[j],rows[i]=rows[i],rows[j]
        pivot=rows[j][j]
        rows[j]=[v/pivot for v in rows[j]]
        for i in range(n):
            if i!=j:
                coef=rows[i][j]
                rows[i]=[v-coef*w for v,w in zip(rows[i],rows[j])]
    return tuple(tuple(row[n:]) for row in rows)


def squared_channels(yhat,y):
    if len(yhat)!=len(y) or any(len(a)!=len(b) for a,b in zip(yhat,y)):
        raise ValueError("prediction and truth shape mismatch")
    return tuple(sum((a-b)**2 for a,b in zip(ac,bc))
                 for ac,bc in zip(zip(*yhat),zip(*y)))


def add_noise(training_rows, eps=0):
    return tuple((a+u*t+eps*t,b-2*u*t)
                 for (u,t),(a,b) in zip(FACT,target(training_rows)))


class Lab(unittest.TestCase):
    def test_balanced_training_and_holdout(self):
        a=design(FACT)
        self.assertEqual(rank(a),3)
        self.assertEqual(mm(tuple(zip(*a)),a),((4,0,0),(0,4,0),(0,0,4)))
        y=add_noise(FACT)
        beta=fit(a,y)
        self.assertEqual(beta,BETA)
        self.assertEqual(squared_channels(mm(a,beta),y),(4,16))
        self.assertEqual(target(HOLD),YH)
        self.assertEqual(squared_channels(mm(design(HOLD),beta),YH),(0,0))

    def test_reduced_model_neither_repairs_truth_nor_uses_holdout(self):
        a=design(FACT,False)
        y=add_noise(FACT)
        b=fit(a,y)
        self.assertEqual(b,BETA[:2])
        self.assertEqual(squared_channels(mm(a,b),y),(40,20))
        self.assertEqual(squared_channels(mm(design(HOLD,False),b),YH),(Q(153,4),Q(17,4)))

    def test_collinear_data_has_rank_loss_and_ambiguous_predictions(self):
        rows=tuple((u,u) for u,v in FACT)
        a=design(rows)
        self.assertEqual(rank(a),2)
        with self.assertRaises(ValueError):
            fit(a,target(rows))
        b=((10,-1),(3,3),(-4,2))
        self.assertEqual(mm(a,b),mm(a,BETA))
        self.assertNotEqual(mm(design(HOLD),b),mm(design(HOLD),BETA))

    def test_weak_excitation_exact_spectrum_and_hidden_parameter_motion(self):
        e=Q(1,1000)
        rows=tuple((u,e*t) for u,t in FACT)
        a=design(rows)
        y=add_noise(rows)
        y2=add_noise(rows,Q(1,100))
        g=mm(tuple(zip(*a)),a)
        self.assertEqual(g,((4,0,0),(0,4,0),(0,0,4*e*e)))
        self.assertEqual(rank(a),3)
        # For this diagonal Gram, the ratio is kappa(A)**2.
        self.assertEqual(g[0][0]/g[2][2],10**6)
        b,b2=fit(a,y),fit(a,y2)
        self.assertEqual(b,BETA)
        self.assertEqual(b2,((10,-1),(2,4),(7,1)))
        self.assertEqual(squared_channels(mm(a,b),y),(4,16))
        self.assertEqual(squared_channels(mm(a,b2),y2),(4,16))
        self.assertEqual(squared_channels(mm(design(HOLD),b2),YH),(425,0))

    def test_interaction_reduces_train_error_but_increases_holdout_error(self):
        a=tuple((1,u,v,u*v) for u,v in FACT)
        h=tuple((1,u,v,u*v) for u,v in HOLD)
        y=add_noise(FACT)
        beta=fit(a,y)
        self.assertEqual(rank(a),4)
        self.assertEqual(beta,BETA+((1,-2),))
        self.assertEqual(squared_channels(mm(a,beta),y),(0,0))
        self.assertEqual(squared_channels(mm(h,beta),YH),(2,8))

    def test_training_only_identifiers(self):
        a=design(FACT)
        beta=fit(a,add_noise(FACT))
        alternate=((999,1),)*len(HOLD)
        self.assertEqual(beta,fit(a,add_noise(FACT)))
        self.assertNotEqual(squared_channels(mm(design(HOLD),beta),YH),
                            squared_channels(mm(design(HOLD),beta),alternate))

    def test_residual_orthogonality_and_reproduce_training_interaction(self):
        a=design(FACT)
        y=add_noise(FACT)
        yh=mm(a,fit(a,y))
        r=tuple(tuple(i-j for i,j in zip(x,z)) for x,z in zip(y,yh))
        self.assertEqual(r,tuple((u*v,-2*u*v) for u,v in FACT))
        self.assertEqual(mm(tuple(zip(*a)),r),((0,0),(0,0),(0,0)))


if __name__=="__main__":
    a=design(FACT)
    y=add_noise(FACT)
    beta=fit(a,y)
    yh=mm(design(HOLD),beta)
    print("fit n=4 withheld n=3 rank",rank(a),"beta",beta,
          "train SSE",squared_channels(mm(a,beta),y),
          "held-out predictions",yh,"held-out SSE",squared_channels(yh,YH),flush=True)
    unittest.main(verbosity=2)
