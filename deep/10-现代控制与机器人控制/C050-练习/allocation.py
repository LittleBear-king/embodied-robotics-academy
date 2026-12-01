"""Synthetic robot effort allocation with exact rational box witnesses."""
from fractions import Fraction as F
from itertools import product
import sys
import unittest

NOM=((F(-1),F(1)),)*3
LOSS=NOM[:2]+((F(0),F(0)),)
STUCK=NOM[:2]+((F(1,2),F(1,2)),)
NORMALS=((1,0),(-1,0),(0,1),(0,-1),(1,-1),(-1,1))


def output(u):
    a,b,c=u
    return (a+c,b+c)


def support(direction, bounds):
    a,b=direction
    return sum(max(c*l,c*h) for c,(l,h) in zip((a,b,a+b),bounds))


def allocate(target,bounds):
    x,y=target
    (l1,h1),(l2,h2),(l3,h3)=bounds
    low=max(l3,x-h1,y-h2)
    high=min(h3,x-l1,y-l2)
    if low>high:
        for n in NORMALS:
            h=support(n,bounds)
            value=sum(p*q for p,q in zip(n,target))
            if value>h:
                return "OUTSIDE", (n,value,h)
        raise AssertionError("no separating direction from the declared axes")
    t=(low+high)/2
    return "EXACT",(x-t,y-t,t)


class Evidence(unittest.TestCase):
    def test_nominal_hexagon_and_loss_square_exact(self):
        vals=[F(k,4) for k in range(-9,10)]
        for x,y in product(vals,repeat=2):
            self.assertEqual(allocate((x,y),NOM)[0]=="EXACT",
                             abs(x)<=2 and abs(y)<=2 and abs(x-y)<=2)
            self.assertEqual(allocate((x,y),LOSS)[0]=="EXACT",
                             max(abs(x),abs(y))<=1)

    def test_rank_pass_does_not_fix_bounded_allocation(self):
        t=(F(3,2),F(3,2))
        state,witness=allocate(t,NOM)
        self.assertEqual(state,"EXACT")
        self.assertEqual(output(witness),t)
        state,(n,y,h)=allocate(t,LOSS)
        self.assertEqual((state,n,y,h),("OUTSIDE",(1,0),F(3,2),F(1)))
        self.assertEqual(allocate((F(1),F(-1)),LOSS),
                         ("EXACT",(F(1),F(-1),F(0))))

    def test_vertex_enumeration_independent_support(self):
        for mode in (NOM,LOSS,STUCK,((F(-1),F(0)),)+NOM[1:]):
            moments=[output(u) for u in product(*mode)]
            for normal in NORMALS+((17,-9),(-8,-13)):
                values=[sum(a*b for a,b in zip(normal,point)) for point in moments]
                self.assertEqual(support(normal,mode),max(values))

    def test_jam_is_not_disconnection(self):
        self.assertEqual(allocate((F(-1),F(-1)),LOSS)[0],"EXACT")
        self.assertEqual(allocate((F(-1),F(-1)),STUCK)[0],"OUTSIDE")
        self.assertEqual(allocate((F(3,2),F(3,2)),STUCK),
                         ("EXACT",(F(1),F(1),F(1,2))))

    def test_ghost_box_corner_and_command_rate(self):
        q=F(3,2)
        status,(n,x,h)=allocate((q,-q),NOM)
        self.assertEqual((status,n,x,h),("OUTSIDE",(1,-1),F(3),F(2)))
        # A named mode may be healthy but allowed to move only ±1/4 this tick.
        narrow=((F(-1,4),F(1,4)),)*2+LOSS[2:]
        self.assertEqual(allocate((F(1,2),F(0)),LOSS)[0],"EXACT")
        self.assertEqual(allocate((F(1,2),F(0)),narrow)[0],"OUTSIDE")


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        for target in ((F(3,2),F(3,2)),(F(3,2),F(-3,2)),(F(-1),F(-1))):
            for mode,box in (("healthy",NOM),("loss",LOSS),("jam",STUCK)):
                print(target,mode,*allocate(target,box))
    else:
        unittest.main()
