from dataclasses import dataclass,replace
from fractions import Fraction as F
from itertools import permutations,product
import unittest
import sys

ORDER=("pitch","speed","left_load")
SPECS={
    "pitch":("mrad","body","paper-pose",3,-10,10,0,10),
    "speed":("mrad/ms","joint","paper-rate",2,-5,5,0,5),
    "left_load":("mN","foot-L","paper-load",4,0,16,8,8),
}

@dataclass(frozen=True)
class Row:
    name:str
    value:int | None
    taken:int
    received:int
    unit:str
    frame:str
    source:str
    epoch:int=2
    version:str="policy-paper-v1"

def make(name,value,t=8,r=9):
    u,f,s,*_=SPECS[name]
    return Row(name,value,t,r,u,f,s)

BASE=(make("pitch",0),make("speed",0),make("left_load",8))

def build(rows,now=10):
    if type(now) is not int or now<0:
        return "INVALID_CUTOFF",()
    output=[]
    for name in ORDER:
        unit,frame,source,age,lo,hi,offset,scale=SPECS[name]
        group=[r for r in rows if r.name==name and type(r.received) is int and r.received<=now]
        if not group:
            output.append((name,"UNAVAILABLE",None,False,None))
            continue
        if len(group)!=1:
            output.append((name,"AMBIGUOUS",None,False,None))
            continue
        r=group[0]
        if (r.version!="policy-paper-v1" or type(r.epoch) is not int or r.epoch!=2
                or (r.unit,r.frame,r.source)!=(unit,frame,source)
                or type(r.taken) is not int or not 0<=r.taken<=r.received
                or r.value is not None and type(r.value) is not int):
            output.append((name,"CONTRACT",None,False,None))
        elif r.value is None:
            output.append((name,"UNKNOWN",None,False,r.taken))
        elif now-r.taken>age:
            output.append((name,"STALE",None,False,r.taken))
        elif not lo<=r.value<=hi:
            output.append((name,"RANGE",None,False,r.taken))
        else:
            output.append((name,"OK",F(r.value-offset,scale),True,r.taken))
    extras=tuple(sorted({r.name for r in rows if r.name not in ORDER
                         and type(r.received) is int and r.received<=now}))
    bad_arrival=any(type(r.received) is not int for r in rows)
    valid=all(r[3] for r in output)
    return ("CONTRACT" if extras or bad_arrival else "COMPLETE" if valid else "INCOMPLETE",
            tuple(output))

class Checks(unittest.TestCase):
    def test_order_zero_and_translation(self):
        expected=("COMPLETE",(("pitch","OK",0,True,8),("speed","OK",0,True,8),
                              ("left_load","OK",0,True,8)))
        for rows in permutations(BASE):
            self.assertEqual(build(rows),expected)
        self.assertEqual(build((BASE[0],BASE[1],replace(BASE[2],value=0)))[1][-1][2],-1)

    def test_pending_and_freshness(self):
        self.assertEqual(build(BASE,8)[1][0][1],"UNAVAILABLE")
        self.assertEqual(build(BASE,10)[0],"COMPLETE")
        self.assertEqual([r[1] for r in build(BASE,11)[1]],["OK","STALE","OK"])
        self.assertEqual(build(BASE[:1]+(replace(BASE[1],received=11),)+BASE[2:],10)[1][1][1],
                         "UNAVAILABLE")

    def test_missing_and_invalid(self):
        for change,why in ((dict(value=None),"UNKNOWN"),(dict(value=11),"RANGE"),
                           (dict(value=True),"CONTRACT"),(dict(unit="rad"),"CONTRACT"),
                           (dict(source="echo"),"CONTRACT"),(dict(frame="joint"),"CONTRACT"),
                           (dict(epoch=1),"CONTRACT"),(dict(taken=10),"CONTRACT"),
                           (dict(version="old"),"CONTRACT")):
            a=build((replace(BASE[0],**change),)+BASE[1:])[1][0]
            self.assertEqual(a[1:4],(why,None,False))
        self.assertEqual(build(BASE+(replace(BASE[0],name="latent"),))[0],"CONTRACT")

    def test_duplicates_and_prefix(self):
        old=replace(BASE[1],value=3)
        self.assertEqual(build(BASE+(old,))[1][1][1],"AMBIGUOUS")
        self.assertEqual(build(BASE+(replace(old,received=11),),10),build(BASE,10))
        self.assertEqual(build(BASE+(replace(old,received=11),),11)[1][1][1],"AMBIGUOUS")

    def test_hidden_states(self):
        worlds=((0,0,8,4),(0,0,8,0))
        observations=tuple(build(tuple(make(n,v) for n,v in zip(ORDER,w))) for w in worlds)
        both_supported=tuple(w[2]>=2 and w[3]>=2 for w in worlds)
        self.assertEqual(observations[0],observations[1])
        self.assertEqual(both_supported,(True,False))

    def test_grid(self):
        count=0
        for p,v,l in product(range(-11,12),range(-6,7),range(-1,18)):
            r=build((make("pitch",p),make("speed",v),make("left_load",l)))
            expected=((abs(p)<=10,p,10),(abs(v)<=5,v,5),(abs(l-8)<=8,l-8,8))
            for actual,(ok,scaled,den) in zip(r[1],expected):
                self.assertEqual(actual[3],ok)
                self.assertEqual(None if actual[2] is None else actual[2]*den,
                                 scaled if ok else None)
            count+=1
        self.assertEqual(count,5681)

def report():
    print("policy-paper-v1; order=pitch,speed,left_load; physical=UNVERIFIED")
    for name,rows,now in (
        ("base",BASE,10),("before-arrival",BASE,8),("stale-speed",BASE,11),
        ("explicit-unknown",(replace(BASE[0],value=None),)+BASE[1:],10),
        ("force-zero",(BASE[0],BASE[1],replace(BASE[2],value=0)),10),
        ("same-value-echo",(replace(BASE[0],source="echo"),)+BASE[1:],10),
        ("duplicate",BASE+(BASE[1],),10),
    ):
        print(name,now,*build(rows,now))
    print("grid=5681; hidden worlds share observable projection; no inference or actuation")

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        report()
    else:
        unittest.main()
