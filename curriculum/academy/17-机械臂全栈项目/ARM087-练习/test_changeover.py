from dataclasses import replace
from itertools import product
from unittest import TestCase
from paper_changeover import Bundle, Kit, Pose, TRIAD, Witness, audit, binding, predict

BASE=Bundle('release-1','robot-A','tip-A','tray-A','zero1','tip1','tray1',
            0,1,(1,2),Pose((2,0),0),Pose((4,5),1))
LIVE=Kit('robot-A','tip-A','tray-A',12)
PROOF=Witness(binding(BASE),LIVE,1,((-1,3),(0,3),(-1,4)),True)

def forward(p,r):
    x,y=p
    for _ in range(r%4):
        x,y=-y,x
    return x,y

def independent(b,q,points):
    basis=(forward((1,0),b.base_tray.turn),forward((0,1),b.base_tray.turn))
    outputs=[]
    for p in points:
        h=forward(p,b.local_tool.turn)
        local=(h[0]+b.local_tool.origin[0],h[1]+b.local_tool.origin[1])
        f=forward(local,q*b.sign-b.zero*b.sign)
        dx=f[0]+b.flange[0]-b.base_tray.origin[0]
        dy=f[1]+b.flange[1]-b.base_tray.origin[1]
        outputs.append(tuple(dx*x+dy*y for x,y in basis))
    return tuple(outputs)

class Changeover(TestCase):
    def test_math_and_false_origin_agreement(self):
        self.assertEqual(predict(BASE,1),PROOF.points)
        self.assertEqual(predict(replace(BASE,zero=1),1)[0],(-3,1))
        self.assertEqual(predict(replace(BASE,base_tray=Pose((4,5),0)),1)[0],(-3,-1))
        new=replace(BASE,release='release-other',tool_id='tip2',local_tool=Pose((2,0),1))
        geom=predict(new,1)
        self.assertEqual(geom[0],PROOF.points[0])
        self.assertEqual(geom,((-1,3),(-1,4),(-2,3)))
        isolated=replace(PROOF,binding=binding(new))
        self.assertEqual(audit(new,new,LIVE,isolated)[0],'residual_reject')

    def test_independent_binding_gates(self):
        self.assertEqual(audit(BASE,BASE,LIVE,PROOF),('paper_match',((0,0),)*3))
        for v in (replace(BASE,zero=1),replace(BASE,tray_id='tray-old'),replace(BASE,tool_id='old')):
            self.assertEqual(audit(v,BASE,LIVE,PROOF)[0],'unapproved_bundle')
        self.assertEqual(audit(BASE,BASE,replace(LIVE,tool='tip-B'),PROOF)[0],'different_kit')
        self.assertEqual(audit(BASE,BASE,replace(LIVE,epoch=13),PROOF)[0],'witness_unproved')
        self.assertEqual(audit(BASE,BASE,LIVE,replace(PROOF,independently_checked=1))[0],'witness_unproved')
        self.assertEqual(audit(BASE,BASE,LIVE,None)[0],'witness_missing')
        bad=replace(PROOF,points=((-1,3),(0,4),(-1,4)))
        self.assertEqual(audit(BASE,BASE,LIVE,bad)[0],'residual_reject')
        self.assertEqual(audit(BASE,BASE,LIVE,bad,tol=1)[0],'paper_match')
        self.assertEqual(audit(BASE,BASE,LIVE,PROOF,tol=True)[0],'invalid_bundle')

    def test_exact_basis_oracle(self):
        n=0
        for raw,z,sign,t,r,p,q in product(range(4),range(4),(-1,1),range(4),range(4),
                                            ((2,0),(-1,2)),((4,5),(2,-1))):
            case=replace(BASE,zero=z,sign=sign,local_tool=Pose(p,t),base_tray=Pose(q,r))
            self.assertEqual(predict(case,raw),independent(case,raw,TRIAD))
            n+=1
        self.assertEqual(n,2048)
