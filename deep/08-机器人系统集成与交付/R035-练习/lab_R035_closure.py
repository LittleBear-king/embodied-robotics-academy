"""Analytic synthetic branch closure; optional genuine MuJoCo forward, never stepping."""
from pathlib import Path
from math import atan2, acos, cos, sin, hypot, isfinite
from sys import argv
import xml.etree.ElementTree as ET
import unittest

LEFT, RIGHT, L = -.08, .08, .1
TARGETS = ((.02,.12),(-.03,.14))
HERE = Path(__file__).resolve().parent
XML = HERE / "closed_chain.xml"


def forward(base, q1, q2):
    return (base+L*cos(q1)+L*cos(q1+q2), L*sin(q1)+L*sin(q1+q2))


def inverse(base, point, elbow):
    if elbow not in (-1, 1) or not all(isfinite(v) for v in point):
        raise ValueError("invalid branch/point")
    x,y=point[0]-base,point[1]
    c=(x*x+y*y-2*L*L)/(2*L*L)
    if not -1+1e-7<c<1-1e-7:
        raise ValueError("target unreachable or near Jacobian rank loss")
    q2=elbow*acos(c)
    q1=atan2(y,x)-atan2(L*sin(q2),L+L*cos(q2))
    return q1,q2


def residual(left,right):
    a,b=forward(LEFT,*left),forward(RIGHT,*right)
    return (a[0]-b[0],a[1]-b[1])


class Checks(unittest.TestCase):
    def test_two_independent_endpoint_receipts(self):
        for p in TARGETS:
            l,r=inverse(LEFT,p,1),inverse(RIGHT,p,-1)
            for q,v,b in ((l,p,LEFT),(r,p,RIGHT)):
                for a,z in zip(forward(b,*q),v):
                    self.assertAlmostEqual(a,z)
                self.assertGreater(abs(L*L*sin(q[1])),1e-4)
            self.assertLess(hypot(*residual(l,r)),1e-12)

    def test_cut_tree_drift_and_held_left_restoration(self):
        l=inverse(LEFT,TARGETS[0],1)
        r=inverse(RIGHT,TARGETS[0],-1)
        bad=(r[0],r[1]+.15)
        self.assertAlmostEqual(hypot(*residual(l,bad)),2*L*sin(.15/2))
        restored=inverse(RIGHT,forward(LEFT,*l),-1)
        self.assertLess(hypot(*residual(l,restored)),1e-12)
        self.assertLess(restored[1],0)

    def test_same_point_does_not_select_unique_branch_or_orientation(self):
        p=TARGETS[0]
        r1,r2=inverse(RIGHT,p,1),inverse(RIGHT,p,-1)
        self.assertGreater(abs(sum(r1)-sum(r2)),.1)
        for a,b in zip(forward(RIGHT,*r1),forward(RIGHT,*r2)):
            self.assertAlmostEqual(a,b)

    def test_unreachable_and_singular_are_refused(self):
        for p in ((RIGHT,.21),(RIGHT,.20),(RIGHT,0),(float("nan"),0)):
            with self.assertRaises(ValueError):
                inverse(RIGHT,p,1)
        p=(-.18,.05)
        inverse(LEFT,p,1)
        with self.assertRaises(ValueError):
            inverse(RIGHT,p,-1)

    def test_static_xml_contract_only(self):
        tree=ET.parse(XML)
        world=tree.find("worldbody")
        self.assertEqual([x.get("name") for x in world.findall("body")],
                         ["left_upper","right_upper"])
        names=[y.get("name") for y in world.findall(".//joint")]
        self.assertEqual(names,["left_1","left_2","right_1","right_2"])
        ends=[y.get("name") for y in world.findall(".//site")]
        connect=tree.find("./equality/connect")
        self.assertEqual(set(ends),{connect.get("site1"),connect.get("site2")})
        self.assertFalse(tree.findall("./equality/weld"))


def real_forward():
    import mujoco
    model=mujoco.MjModel.from_xml_path(str(XML))
    d=mujoco.MjData(model)
    site=[mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_SITE,n)
          for n in ("tip_left","tip_right")]
    print("ACTUAL_MJCF_LOAD_AND_FORWARD_ONLY",mujoco.__version__,
          "nq",model.nq,"neq",model.neq)
    assert (model.nq,model.neq)==(4,1)
    mujoco.mj_forward(model,d)
    p=d.site_xpos[site[0]]-d.site_xpos[site[1]]
    assert abs(float(p[0])+.16) < 1e-10
    print("default tip residual m",tuple(float(x) for x in p))
    for t in TARGETS:
        q=(*inverse(LEFT,t,1),*inverse(RIGHT,t,-1))
        for name, val in zip(("left_1","left_2","right_1","right_2"),q):
            j=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_JOINT,name)
            d.qpos[model.jnt_qposadr[j]]=val
        mujoco.mj_forward(model,d)
        p=d.site_xpos[site[0]]-d.site_xpos[site[1]]
        assert all(abs(float(x))<1e-10 for x in p)
        assert all(abs(float(x)-v)<1e-10 for x,v in zip(d.site_xpos[site[0]],(*t,0)))
        print("feed closed qpos, residual m",tuple(float(x) for x in p))


if __name__=="__main__":
    if argv[1:]==["--mujoco"]:
        real_forward()
    elif not argv[1:]:
        q=inverse(LEFT,TARGETS[0],1)
        r=inverse(RIGHT,TARGETS[0],-1)
        print("analytic residual m",residual(q,r),
              "tree-cut perturbed m",hypot(*residual(q,(r[0],r[1]+.15))))
        print("DEFAULT RUN IS ANALYTIC + STRUCTURAL XML ONLY; no engine loaded")
        unittest.main(verbosity=2)
    else:
        raise SystemExit("use no arguments or --mujoco")
