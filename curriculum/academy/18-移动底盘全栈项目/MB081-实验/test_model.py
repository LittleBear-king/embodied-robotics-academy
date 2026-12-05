from fractions import Fraction as F
from itertools import permutations,product
from pathlib import Path
import json
import unittest
from model import report,frame

DATA=json.loads(Path(__file__).with_name("cases.json").read_text())


def push(r,p,t,point):
    v=list(t) if point else [0,0,0]
    for j,value in enumerate(p):
        i=next(i for i in range(3) if r[i][j])
        v[i]+=r[i][j]*value
    return tuple(v)


def oracle(rows,scale,outer,inner):
    def in_B(x,point):
        mid=push(inner["axes"],x,inner["origin"],point)
        return push(outer["axes"],mid,outer["origin"],point)
    points=[(F(m),in_B(tuple(F(x)*F(scale) for x in p),True)) for m,p in rows]
    mass=sum(m for m,_ in points)
    center=tuple(sum(m*p[i] for m,p in points)/mass for i in range(3))
    def tensor(reference):
        ans=[[F(0) for _ in range(3)] for _ in range(3)]
        for m,p in points:
            x,y,z=(a-b for a,b in zip(p,reference))
            terms=((y*y+z*z,-x*y,-x*z),(-x*y,x*x+z*z,-y*z),(-x*z,-y*z,x*x+y*y))
            for i,j in product(range(3),repeat=2):
                ans[i][j]+=m*terms[i][j]
        return tuple(map(tuple,ans))
    return in_B((0,0,0),True),in_B((1,0,0),False),mass,center,tensor(center),tensor((0,0,0))


class Paper(unittest.TestCase):
    def test_install_anchors(self):
        r=report(DATA)
        self.assertEqual(r["wheel_point"],(0,4,1))
        self.assertEqual(r["wheel_axis"],(0,1,0))
        self.assertEqual(r["wheel_zero"],(-1,0,0))
        self.assertEqual(r["camera_point"],(1,3,3))
        self.assertEqual(r["camera_forward"],(0,1,0))
        self.assertEqual(r["camera_up"],(0,0,-1))
        with self.assertRaises(ValueError):
            frame(dict(axes=[[-1,0,0],[0,1,0],[0,0,1]],origin=[0,0,0]))
        with self.assertRaises(ValueError):
            report(dict(DATA,scale=0))

    def test_independent_points(self):
        rotations=[]
        for perm,signs in product(permutations(range(3)),product((-1,1),repeat=3)):
            flips=sum(perm[i]>perm[j] for i in range(3) for j in range(i+1,3))
            if (-1)**flips*signs[0]*signs[1]*signs[2]==1:
                rotations.append(tuple(tuple(signs[j] if perm[j]==i else 0
                                             for j in range(3)) for i in range(3)))
        self.assertEqual(len(rotations),24)
        count=0
        fields=("wheel_point","wheel_axis","mass","center","inertia_com","inertia_origin")
        for a,b,s,shift in product(rotations,rotations,(F(1,3),1,2),((0,0,0),(2,-1,3))):
            A=dict(axes=a,origin=shift)
            B=dict(axes=b,origin=(1,2,-1))
            case=dict(DATA,scale=s,outer=A,wheel=B)
            r=report(case)
            self.assertEqual(tuple(r[k] for k in fields),oracle(DATA["masses"],s,A,B))
            count+=1
        self.assertEqual(count,3456)

    def test_units_and_origin(self):
        r=report(DATA)
        other=report(dict(DATA,scale="1/6",masses=[[m,[3*x for x in p]] for m,p in DATA["masses"]]))
        self.assertEqual(r,other)
        moved=report(dict(DATA,outer=dict(DATA["outer"],origin=[4,3,1])))
        self.assertEqual(r["inertia_com"],moved["inertia_com"])
        self.assertNotEqual(r["inertia_origin"],moved["inertia_origin"])
