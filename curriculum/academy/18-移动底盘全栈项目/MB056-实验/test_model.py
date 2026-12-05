from fractions import Fraction as F
from itertools import product
from unittest import TestCase
from model import update,load


class Audit(TestCase):
    def test_scenarios(self):
        c=load()
        self.assertEqual(update(c['prefer_measurement'])['m'],[F(62,5)])
        self.assertEqual(update(c['prefer_prediction'])['m'],[F(53,5)])
        self.assertEqual(update(c['prefer_measurement'])['P'],update(c['prefer_prediction'])['P'])
        self.assertEqual(update(c['planar'])['P'],[[F(4,5),F(1,5),F(2,5)],[F(1,5),F(14,5),F(-2,5)],[F(2,5),F(-2,5),F(6,5)]])
        self.assertEqual(update(c['sum_observation'])['P'],[[F(1,2),F(-1,2),0],[F(-1,2),F(1,2),0],[0,0,0]])
        a=update(c['planar'])
        b=update(dict(c['planar'],H=[2,0,0],z=26,R=4))
        self.assertEqual((a['m'],a['P']),(b['m'],b['P']))

    def test_finite_worlds_and_orthogonality(self):
        vals=list(product((-1,0,1),repeat=3))
        base=load()['planar']
        for u,h,amp in product(vals,vals,(0,1,2)):
            p=[[a*b for b in u] for a in u]
            out=update(dict(base,P=p,H=h,R=amp**2))
            if out['status']!='updated':
                self.assertEqual(amp,0)
                self.assertEqual(sum(a*b for a,b in zip(u,h)),0)
                continue
            worlds=[]
            for se,sv in product((-1,1),repeat=2):
                err=[se*x for x in u]
                innov=sum(x*y for x,y in zip(err,h))+sv*amp
                residual=[e-k*innov for e,k in zip(err,out['gain'])]
                worlds.append((innov,residual))
            for i in range(3):
                self.assertEqual(sum(z*e[i] for z,e in worlds),0)
                for j in range(3):
                    self.assertEqual(sum(F(e[i]*e[j],4) for _,e in worlds),out['P'][i][j])

    def test_hold_and_limits(self):
        c=load()['prefer_measurement']
        for patch,status in [({'z':None},'held_missing'),({'independent':False},'held_contract'),({'aligned':False},'held_contract')]:
            self.assertEqual(update(dict(c,**patch)),dict(status=status,m=[10],P=[[4]]))
        same=update(dict(c,z=10))
        self.assertEqual((same['m'],same['P']),([10],[[F(4,5)]]))
        self.assertEqual(update(dict(c,P=[[0]],R=0))['status'],'degenerate_conflict')
        self.assertEqual(update(dict(c,P=[[0]],R=0,z=10))['status'],'degenerate_consistent')
        self.assertEqual(update(dict(c,R=-1))['status'],'invalid_measurement_model')
        self.assertEqual(update(dict(c,P=[[-1]]))['status'],'invalid_covariance')
        b=load()['planar']
        for p in ([[1,2,0],[2,1,0],[0,0,1]],[[1,1,0],[0,1,0],[0,0,1]]):
            self.assertEqual(update(dict(b,P=p))['status'],'invalid_covariance')
