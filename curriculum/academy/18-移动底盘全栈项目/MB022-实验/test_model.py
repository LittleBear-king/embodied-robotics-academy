import itertools
import unittest
from fractions import Fraction as F
from model import account

class ModelTest(unittest.TestCase):
    def test_manual(self):
        base=(2,10,('3/5','4/5'),'1/10','1/10',2)
        self.assertEqual(('synthetic_demand',(16,12,F(8,5),0,F(68,5),F(34,25),F(17,25))),account(*base,1,0,'steady'))
        self.assertEqual(('synthetic_demand',(16,12,F(8,5),1,F(73,5),F(73,50),F(73,100))),account(*base,1,'1/2','rolling_accel'))
    def test_independent_energy(self):
        count=0
        for mass,(rise,run,length),c,a,r,n in itertools.product((1,2,4),((0,1,1),(3,4,5),(5,12,13)),(0,F(1,10),F(1,4)),(0,F(1,2),2),(F(1,10),F(1,5),1),(1,2)):
            # Begin with a virtual positive speed; compute energy ledger over
            # two time units via endpoints, not component-force addition.
            v0=F(1); v1=v0+2*a; ds=v1+v0
            dh=F(rise,length)*ds
            dx=F(run,length)*ds
            dU=mass*10*dh
            dK=mass*(v1**2-v0**2)/2
            dissipated=c*mass*10*dx
            tau=(dK+dU+dissipated)/(ds/r)
            key,row=account(mass,10,(F(rise,length),F(run,length)),c,r,n,v0,a,'steady' if a==0 else 'rolling_accel')
            self.assertEqual('synthetic_demand',key)
            self.assertEqual((tau,tau/n),row[-2:])
            self.assertEqual((dU/ds,dissipated/ds,dK/ds),row[1:4])
            count+=1
        self.assertEqual(486,count)
    def test_gates(self):
        a=(2,10,('3/5','4/5'),'1/10','1/10',2)
        self.assertEqual(('breakaway_unmodeled',None),account(*a,0,0,'stopped'))
        self.assertEqual(('outside_rolling_branch',None),account(*a,-1,0,'steady'))
        self.assertEqual(('outside_rolling_branch',None),account(*a,1,1,'steady'))
        self.assertEqual(('uncovered',None),account(*a,1,0,'steady',False))
    def test_split_and_radius(self):
        args=(2,10,('3/5','4/5'),'1/10')
        a=account(*args,'1/10',2,1,0,'steady')[1]
        b=account(*args,'1/5',4,1,0,'steady')[1]
        self.assertEqual(a[:5],b[:5])
        self.assertEqual((2*a[-2],a[-1]),b[-2:])
