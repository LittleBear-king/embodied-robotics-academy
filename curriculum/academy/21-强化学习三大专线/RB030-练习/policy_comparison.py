from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import product
import unittest
import sys

@dataclass(frozen=True)
class Attempt:
    key:str="base"
    support:tuple=((4,4),(4,4),(4,4))
    center:int=3
    phase_stamp:int=5
    swing_height:int=4
    yaw:int=-179
    pd_raw:int=6
    vel_capture:int=8
    vel_received:int=9
    friction:F=F(1)
    stop:tuple=(4,0,1,-1)
    version:str="rule-paper-v1"
    frame:str="paper-A"
    units:tuple=("ms","mm","deg","mN","mN*m","mrad/ms")
    source:str="paper-fixture"
    epoch:int=2

NAMES=("support","center","phase","clearance","yaw","effort","velocity","slope")
NOW=10
START=20

def qualified(a):
    return (a.version=="rule-paper-v1" and a.frame=="paper-A"
            and a.units==("ms","mm","deg","mN","mN*m","mrad/ms")
            and a.source=="paper-fixture" and type(a.epoch) is int and a.epoch==2
            and type(a.support) is tuple and len(a.support)==3
            and all(type(x) is tuple and len(x)==2 and
                    all(v is None or type(v) is int and v>=0 for v in x) for x in a.support)
            and all(type(v) is int for v in (a.center,a.phase_stamp,a.swing_height,a.yaw,
                    a.pd_raw,a.vel_capture,a.vel_received))
            and a.swing_height>=0 and 0<a.phase_stamp<10
            and 0<=a.vel_capture<=a.vel_received
            and type(a.friction) is F and a.friction>=0
            )

def stop_audit(values):
    if (type(values) is not tuple or len(values)!=4 or
            any(v is not None and type(v) is not int for v in values)):
        return ("INVALID_POST",None)
    flags="".join("U" if v is None else "G" if abs(v)<=1 else "B" for v in values)
    i=flags.find("GGG")
    if i>=0:
        return "SAMPLED_STOP",START+i+1
    return ("UNRESOLVED" if "GGG" in flags.replace("U","G")
            else "NO_SAMPLED_STOP",None)

def candidate(a,policy):
    if policy not in ("PLAIN","CONTRACT") or not qualified(a):
        return "INVALID",(),None
    b=tuple(l is not None and r is not None and l>=2 and r>=2 and 7<=l+r<=9
            for l,r in a.support)
    known_bad=any(l is not None and r is not None and not z
                  for (l,r),z in zip(a.support,b))
    pre=(
        "P" if all(b) else "F" if known_bad else "U",
        "P" if 0<=a.center-2 and a.center+2<=6 else "F",
        "P" if F(2,5)<=F(a.phase_stamp,10)<=F(3,5) else "F",
        "P" if F(24*a.swing_height,25)>=3 else "F",
        "P" if abs((179-a.yaw+180)%360-180)<=3 else "F",
        "P" if abs(a.pd_raw)<=8 else "F",
        "U" if a.vel_received>NOW else "P" if NOW-a.vel_capture<=3 else "F",
        "P" if 16*a.friction>=12 else "F",
    )
    plain=(all(l is not None and r is not None and l+r==8 for l,r in a.support)
           and 0<=a.center<=6)
    token="ADVANCE" if (plain if policy=="PLAIN" else all(c=="P" for c in pre)) else "HOLD"
    return token,tuple(zip(NAMES,pre)),max(-8,min(8,a.pd_raw))

def paired(a):
    return candidate(a,"PLAIN"),candidate(a,"CONTRACT"),stop_audit(a.stop)

BASE=Attempt()
CASES=(BASE,replace(BASE,key="single-side",support=((4,4),(0,8),(4,4))),
       replace(BASE,key="center-robust",center=1),replace(BASE,key="phase",phase_stamp=2),
       replace(BASE,key="low-swing",swing_height=2),replace(BASE,key="yaw",yaw=170),
       replace(BASE,key="saturated",pd_raw=12),replace(BASE,key="freshness",vel_capture=6),
       replace(BASE,key="pending",vel_received=11),replace(BASE,key="slope",friction=F(1,2)),
       replace(BASE,key="stop-gap",stop=(4,0,None,0)),
       replace(BASE,key="first-zero-only",stop=(4,0,4,0)),
       replace(BASE,key="invalid",source="echo"))

class Checks(unittest.TestCase):
    def test_isolation(self):
        self.assertEqual(paired(BASE)[0][0],"ADVANCE")
        self.assertEqual(paired(BASE)[1][0],"ADVANCE")
        for a,tags in zip(CASES[1:10],("support","center","phase","clearance","yaw",
                                         "effort","velocity","velocity","slope")):
            p,c,_=paired(a)
            self.assertEqual((p[0],c[0]),("ADVANCE","HOLD"))
            self.assertEqual([k for k,v in c[1] if v!="P"],[tags])

    def test_terminal_independence(self):
        for a, expected in zip(CASES[10:12],("UNRESOLVED","NO_SAMPLED_STOP")):
            self.assertEqual(paired(a)[:2],paired(BASE)[:2])
            self.assertEqual(paired(a)[2],(expected,None))
        self.assertEqual(paired(BASE)[2],("SAMPLED_STOP",22))
        self.assertEqual(paired(replace(BASE,stop=()))[:2],paired(BASE)[:2])

    def test_contract(self):
        for kw in (dict(epoch=1),dict(source="echo"),dict(frame="other"),
                   dict(units=("m","s")),dict(version="old"),dict(vel_received=7),
                   dict(pd_raw=True)):
            self.assertEqual(candidate(replace(BASE,**kw),"CONTRACT")[0],"INVALID")
        self.assertEqual(candidate(BASE,"AUTO")[0],"INVALID")

    def test_boundaries(self):
        a=replace(BASE,center=2,phase_stamp=4,yaw=176,pd_raw=-8,vel_capture=7,friction=F(3,4))
        self.assertEqual(candidate(a,"CONTRACT")[0],"ADVANCE")
        reverse=replace(BASE,support=((2,5),(4,4),(4,4)))
        self.assertEqual((candidate(reverse,"PLAIN")[0],candidate(reverse,"CONTRACT")[0]),
                         ("HOLD","ADVANCE"))
        self.assertEqual(candidate(replace(BASE,support=((4,4),(None,4),(4,4))),"CONTRACT")[1][0],
                         ("support","U"))
        self.assertEqual(candidate(replace(BASE,pd_raw=12),"CONTRACT")[2],8)

    def test_post_grid(self):
        for codes in product("GBU",repeat=4):
            s="".join(codes)
            values=tuple({"G":1,"B":2,"U":None}[c] for c in codes)
            first=next((i for i in range(2) if all(c=="G" for c in codes[i:i+3])),None)
            possible=any("B" not in s[i:i+3] for i in range(2))
            self.assertEqual(stop_audit(values),("SAMPLED_STOP",START+first+1) if first is not None
                             else ("UNRESOLVED" if possible else "NO_SAMPLED_STOP",None))

    def test_counts(self):
        for p,n in (("PLAIN",12),("CONTRACT",3)):
            self.assertEqual(sum(candidate(a,p)[0]=="ADVANCE" for a in CASES),n)
        self.assertEqual(sum(a.source=="paper-fixture" for a in CASES),12)

def report():
    print("rule-paper-v1; paper-A; epoch=2 decision=10ms stop-request=20ms; physical=UNVERIFIED")
    for a in CASES:
        p,c,s=paired(a)
        print(a.key,p[0],c[0],tuple(t for t in c[1] if t[1]!="P"),c[2],s)
    print("planned=13 valid-pre=12; advance=12/3 plain/contract; post-grid=81")
    print("decision tokens only; terminal evidence is not a pre-decision input")

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        report()
    else:
        unittest.main()
