from fractions import Fraction as F
from itertools import product
from unittest import TestCase
from model import predict,load


def outer(v):
    return [[x*y for y in v] for x in v]


def direct_worlds(q,u,w,distance,track):
    f=((1,0),(0,1),(-1,0),(0,-1))[q]
    n=((0,1),(-1,0),(0,-1),(1,0))[q]
    results=[]
    for i,j in product((-1,1),repeat=2):
        x,y,a=(i*t for t in u)
        wl,wr=(j*t for t in w)
        ave=F(wl+wr,2)
        results.append((x+ave*f[0]+a*distance*n[0],y+ave*f[1]+a*distance*n[1],a+F(wr-wl,track)))
    means=[F(sum(col),len(results)) for col in zip(*results)]
    return [[sum((v[i]-means[i])*(v[j]-means[j]) for v in results)/len(results)
             for j in range(3)] for i in range(3)]


class Audit(TestCase):
    def test_named(self):
        c=load()
        self.assertEqual(predict(c['east'])['P'],[[1,0,F(1,2)],[0,4,2],[F(1,2),2,2]])
        self.assertEqual(predict(c['north'])['P'],[[4,0,-2],[0,1,F(1,2)],[-2,F(1,2),2]])
        self.assertEqual(predict(c['common'])['P'],[[4,0,0],[0,0,0],[0,0,0]])
        self.assertEqual(predict(c['opposed'])['P'],[[0,0,0],[0,0,0],[0,0,4]])

    def test_world_oracle(self):
        b=load()['east']
        for h,s,u,w in product(range(4),range(-1,2),product((-1,0,1),repeat=3),product((-1,0,1),repeat=2)):
            obs=predict(dict(b,heading=h,left=s,right=s,P=outer(u),Q=outer(w)))
            self.assertEqual(obs['P'],direct_worlds(h,u,w,s,2))
            self.assertEqual(obs['P'],[list(row) for row in zip(*obs['P'])])

    def test_rejections(self):
        b=load()['east']
        for p in ([[1,2,0],[2,1,0],[0,0,1]],[[1,0,0],[1,1,0],[0,0,1]],[[None,0,0],[0,1,0],[0,0,1]],[[0]]):
            self.assertEqual(predict(dict(b,P=p)),{'status':'invalid_covariance'})
        self.assertEqual(predict(dict(b,track=0)),{'status':'out_of_scope'})
        self.assertEqual(predict(dict(b,heading=4)),{'status':'out_of_scope'})
        self.assertEqual(predict(dict(b,independent=False)),{'status':'joint_model_needed'})

    def test_rotation_equivariance(self):
        b=load()['east']
        i=(1,0,2)
        sign=(-1,1,1)
        def turn(p):
            return [[sign[a]*sign[z]*p[i[a]][i[z]] for z in range(3)] for a in range(3)]
        for u in product((-1,0,1),repeat=3):
            east=predict(dict(b,P=outer(u)))['P']
            north=predict(dict(b,heading=1,P=turn(outer(u))))['P']
            self.assertEqual(north,turn(east))
