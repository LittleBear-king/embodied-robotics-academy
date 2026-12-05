from itertools import product
from unittest import TestCase
from model import run,load


def oracle(deadline,budget,events):
    effective=[(i,v,k) for i,e in enumerate(events,1)
               if e is not None for v,k,f,z in [e]
               if f and k in {'failed','eligible_original','eligible_alternative'} and v>0]
    highs=[(i,v,k) for i,v,k in effective if all(pr<v for j,pr,_ in effective if j<i)]
    fs=[i for i,v,k in highs if k=='failed']
    stops=[(deadline,1,'deadline')]
    stops.extend((i,0,'cancelled') for i,e in enumerate(events,1) if e is not None and e[3])
    stops.extend((i,2,k) for i,v,k in highs if k!='failed')
    if len(fs)>=budget:
        stops.append((fs[budget-1],2,'budget'))
    end,priority,leaf=min(stops)
    out=[]
    for t in range(1,len(events)+1):
        prefix=[(i,v,k) for i,v,k in highs if i<=t and (i<end or i==end and priority==2)]
        out.append((leaf if t>=end else 'waiting',
                    max((v for i,v,k in prefix),default=0),
                    sum(k=='failed' for i,v,k in prefix)))
    return out


class Audit(TestCase):
    def test_fixed_leaves(self):
        c=load()
        for key,end in [('wait_then_deadline',('deadline',1,1)),('alternative',('eligible_alternative',2,1)),
                        ('budget',('budget',2,2)),('cancel',('cancelled',1,1))]:
            result=run(c['deadline'],c['budget'],c['scenes'][key])
            self.assertEqual(result[-1],end)
            self.assertEqual(result,oracle(c['deadline'],c['budget'],c['scenes'][key]))

    def test_exhaustive_prefix_oracle(self):
        e=(None,(1,'failed',True,False),(2,'failed',True,False),
           (1,'eligible_original',True,False),(2,'eligible_alternative',True,False),
           (3,'eligible_original',False,False),(3,'eligible_original',True,True))
        for flags,d,b in product(product(e,repeat=4),(2,4),(1,2)):
            self.assertEqual(run(d,b,flags),oracle(d,b,flags))

    def test_cancel_priority_and_new_evidence(self):
        e=(1,'eligible_alternative',True,True)
        self.assertEqual(run(1,1,[e]),[('cancelled',0,0)])
        self.assertEqual(run(3,1,[(8,'eligible_original',False,False),
                                  (1,'eligible_alternative',True,False)]),
                         [('waiting',0,0),('eligible_alternative',1,0)])
