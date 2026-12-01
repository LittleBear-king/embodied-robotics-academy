"""Audit-only periodic contact table and static vertical-load witnesses."""
import sys
import unittest

FEET=("FL","FR","HL","HR")
POS={"FL":(.2,.12),"FR":(.2,-.12),"HL":(-.2,.12),"HR":(-.2,-.12)}
START={"FL":0,"FR":50,"HL":50,"HR":0}
A=("FL","HR")
B=("FR","HL")
PERIOD=100
EPS=1e-9


def planned(tick,duty=60):
    if not 0<duty<=PERIOD:
        raise ValueError("stance must be in (0,period]")
    return tuple(f for f in FEET if (tick-START[f])%PERIOD<duty)


def match(tick,duty=60,available=FEET):
    return tuple(f for f in planned(tick,duty) if f in available)


def cross(a,b):
    return a[0]*b[1]-a[1]*b[0]


def sub(a,b):
    return a[0]-b[0],a[1]-b[1]


def static_loads(active,target=(0.,0.),normal=60.,cap=35.):
    """Find a witness for equal foot caps in this fixed two-by-two rectangle."""
    active=tuple(active)
    count=len(active)
    if normal<=0 or cap<=0:
        raise ValueError("positive nominal weight and capacity required")
    if normal>count*cap+EPS:
        return "normal_capacity",None
    if count==1:
        weights=(1.,)
    elif count==2:
        u=sub(POS[active[1]],POS[active[0]])
        p=sub(target,POS[active[0]])
        alpha=sum(x*y for x,y in zip(u,p))/sum(x*x for x in u)
        weights=(1-alpha,alpha)
    elif count==3:
        p0,p1,p2=(POS[f] for f in active)
        u,v,p=sub(p1,p0),sub(p2,p0),sub(target,p0)
        alpha,beta=cross(p,v)/cross(u,v),cross(u,p)/cross(u,v)
        weights=(1-alpha-beta,alpha,beta)
    else:
        if active!=FEET:
            raise ValueError("ordered full rectangle required")
        front=normal*(target[0]+.2)/.4
        left=normal*(target[1]+.12)/.24
        low=max(0.,front-cap,left-cap,front+left-normal)
        high=min(cap,front,left,cap+front+left-normal)
        if low>high+EPS:
            return "geometry_or_capacity",None
        z=(low+high)/2
        weights=tuple(x/normal for x in (z,front-z,left-z,normal-front-left+z))
    if min(weights)<-EPS:
        return "support_geometry",None
    if any(abs(sum(w*POS[f][i] for f,w in zip(active,weights))-target[i])>EPS
           for i in range(2)):
        return "support_geometry",None
    loads=tuple(w*normal for w in weights)
    if max(loads)>cap+EPS:
        return "normal_capacity",None
    return "valid",tuple(zip(active,loads))


def moments(forces):
    return (sum(n for f,n in forces),
            *(sum(POS[f][i]*n for f,n in forces) for i in range(2)))


class Evidence(unittest.TestCase):
    def test_wrap_half_open_and_exact_overlap_counts(self):
        self.assertEqual(planned(0),FEET)
        self.assertEqual(planned(9),FEET)
        self.assertEqual(planned(10),A)
        self.assertEqual(planned(49),A)
        self.assertEqual(planned(50),FEET)
        self.assertEqual(planned(60),B)
        self.assertEqual(planned(100),planned(0))
        self.assertEqual(sum(planned(k)==FEET for k in range(100)),20)

    def test_subhalf_duty_gap_and_half_duty_zero_overlap(self):
        self.assertEqual([k for k in range(100) if not planned(k,45)],
                         list(range(45,50))+list(range(95,100)))
        self.assertTrue(all(len(planned(k,50))==2 for k in range(100)))

    def test_one_delayed_touchdown_can_destroy_capacity(self):
        self.assertEqual(match(3,50,("FR","HL","HR")),("HR",))
        self.assertEqual(static_loads(match(3,50,("FR","HL","HR")))[0],"normal_capacity")
        self.assertEqual(match(3,50,("FR","HL")),())
        self.assertEqual(static_loads(match(3,60,("FR","HL","HR")))[0],"valid")

    def test_same_pressure_point_differs_by_phase_and_moment(self):
        shifted=(0.,.035)
        code,forces=static_loads(planned(7),shifted)
        self.assertEqual(code,"valid")
        self.assertAlmostEqual(moments(forces)[0],60.)
        self.assertAlmostEqual(moments(forces)[1],0.)
        self.assertAlmostEqual(moments(forces)[2],2.1)
        self.assertEqual(static_loads(planned(12),shifted)[0],"support_geometry")
        self.assertEqual(static_loads(planned(12),normal=60.),
                         ("valid",(("FL",30.),("HR",30.))))

    def test_inside_rectangle_does_not_imply_individual_cap(self):
        self.assertEqual(static_loads(FEET,(.19,.115))[0],"geometry_or_capacity")
        code,forces=static_loads(FEET,(.01,-.02))
        self.assertEqual(code,"valid")
        n,mx,my=moments(forces)
        self.assertAlmostEqual(n,60.)
        self.assertAlmostEqual(mx,.6)
        self.assertAlmostEqual(my,-1.2)


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        for k in (0,9,10,49,50,59,60,99,100):
            print(k,planned(k),static_loads(planned(k),(0.,.035))[0])
        print("delay window",match(3,50,("FR","HL","HR")),
              static_loads(match(3,50,("FR","HL","HR"))))
    else:
        unittest.main()
