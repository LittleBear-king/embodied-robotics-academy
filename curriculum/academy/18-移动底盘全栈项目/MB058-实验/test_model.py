from fractions import Fraction as F
from itertools import product
from unittest import TestCase
from model import describe,load


def vec(c):
    return int(c.real),int(c.imag)


def det(a,b):
    return a[0]*b[1]-a[1]*b[0]


def geometry(c):
    k=(1j)**c['heading']
    o=vec(complex(*c['xy'])+k*complex(*c['shift']))
    d=vec(k*((1j)**c['mount'])*((1j)**c['ray']))
    a,b=c['normal']
    p=(F(a*c['c'],a*a+b*b),F(b*c['c'],a*a+b*b))
    shift=(p[0]-o[0],p[1]-o[1])
    tangent=(-b,a)
    den=det(d,tangent)
    num=det(shift,tangent)
    if den==0:
        return ('coincident' if num==0 else 'parallel',None)
    s=num/den
    return ('hit',s) if s>=0 else ('behind',None)


class Tests(TestCase):
    def test_named(self):
        c=load()
        r={k:describe(dict(c['reference'],**v)) for k,v in c['variants'].items()}
        self.assertEqual([r[k]['range'] for k in ('flat_A','flat_B','slant_A','slant_B','rotated_B','zero')],[5,5,5,3,3,0])
        self.assertEqual(r['rotated_B']['point'],(-2,4))
        self.assertEqual(r['slant_B']['center_distance2'],18)
        self.assertEqual([r[k]['state'] for k in ('behind','parallel','coincident','bad')],
                         ['behind','parallel','coincident','invalid_geometry'])

    def test_independent_area_oracle(self):
        base=load()['reference']
        for h,m,q,shift,n,c in product(range(4),range(4),range(4),[(1,2),(-1,0)],[(1,0),(1,1),(-2,1)],[-1,2,6]):
            case=dict(base,heading=h,mount=m,ray=q,xy=(2,-1),shift=shift,normal=n,c=c)
            outcome=describe(case)
            label,extent=geometry(case)
            self.assertEqual(outcome['state'],label)
            if label=='hit':
                self.assertEqual(outcome['range'],extent)
                self.assertEqual(sum(x*y for x,y in zip(outcome['point'],n)),c)
            scaled=describe(dict(case,c=-3*c,normal=[-3*x for x in n]))
            self.assertEqual(outcome,scaled)

    def test_origin_translation(self):
        c=dict(load()['reference'],normal=(2,1),c=12,shift=(1,2))
        old=describe(c)
        shifted=dict(c,xy=(-3,4),c=12-6+4)
        new=describe(shifted)
        self.assertEqual(old['range'],new['range'])
        self.assertEqual(new['point'],(old['point'][0]-3,old['point'][1]+4))
        self.assertEqual(old['center_distance2'],new['center_distance2'])
