from dataclasses import replace
from fractions import Fraction as Q
from itertools import combinations,product
from unittest import TestCase
from paper_precision import Metrics, Reading, analyze

def rows(vals,c='A'):
    return tuple(Reading(str(i),c,v) for i,v in enumerate(vals))

def independent(samples,reference):
    xs=[x for x in samples if x is not None]
    n=len(xs)
    if n==0:
        return Metrics(len(samples),0,None,None,None,None,None)
    pairwise=sum((x-y)**2 for x,y in combinations(xs,2))
    m=Q(sum(xs),n)
    spread=Q(pairwise,n*n)
    s=Q(pairwise,n*(n-1)) if n>1 else None
    if reference is not None:
        # All integer reference endpoints and the clipped sample mean lie on this rational grid.
        worlds=[Q(k,n) for k in range(reference[0]*n,reference[1]*n+1)]
        e=[Q(sum(x-r for x in xs),n) for r in worlds]
        l=[Q(sum((x-r)**2 for x in xs),n) for r in worlds]
        biases=(min(e),max(e))
        cost=(min(l),max(l))
    else:
        biases=cost=None
    return Metrics(len(samples),n,m,spread,s,biases,cost)

class Precision(TestCase):
    def test_bias_vs_spread(self):
        a=analyze(rows((104,105,106)),'A',(100,100))
        b=analyze(rows((97,100,103)),'A',(100,100))
        self.assertEqual(a,Metrics(3,3,Q(105),Q(2,3),Q(1),(Q(5),Q(5)),(Q(77,3),Q(77,3))))
        self.assertEqual(b,Metrics(3,3,Q(100),Q(6),Q(9),(Q(0),Q(0)),(Q(6),Q(6))))
        c=analyze(rows((104,105,106)),'A',(104,106))
        self.assertEqual((c.signed_bias,c.mse),((-1,1),(Q(2,3),Q(5,3))))
        d=analyze(rows((204,205,206)),'A',(200,200))
        self.assertEqual((d.signed_bias,d.mse,d.centered_mean_square),(a.signed_bias,a.mse,a.centered_mean_square))

    def test_missing_and_scope_gates(self):
        a=analyze(rows((None,105)),'A',(100,100))
        self.assertEqual((a.scheduled,a.available,a.centered_mean_square,a.sample_variance),(2,1,0,None))
        self.assertIsNone(analyze(rows((104,105,106)),'A').signed_bias)
        self.assertIsNone(analyze(rows((None,)),'A',(100,100)).mean)
        with self.assertRaises(ValueError): analyze(rows((100,),'B'),'A',(100,100))
        with self.assertRaises(ValueError): analyze(rows((True,)),'A',(100,100))
        with self.assertRaises(ValueError): analyze(rows((100,)),'A',(101,100))
        x=rows((100,102))
        with self.assertRaises(ValueError): analyze((x[0],replace(x[1],key=x[0].key)),'A')

    def test_independent_pairwise_and_reference_worlds(self):
        n=0
        for xs,ref in product(product((None,97,100,105),repeat=4),((100,100),(98,102),None)):
            self.assertEqual(analyze(rows(xs),'A',ref),independent(xs,ref),(xs,ref))
            n+=1
        self.assertEqual(n,768)
