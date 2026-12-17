"""Fictional form audit only. No device, physical state or control."""
from itertools import product
KEYS=("paper-caption","prop-register")
ROLES=("blue","red")
VOTES=("agree","disagree")

def validate(rev,tick,decl,evidence,votes):
    if type(rev) is not int or type(tick) is not int or tick<0 or type(decl) is not bool:
        raise ValueError("invalid form")
    for key,r,t in evidence:
        if key not in KEYS or type(r) is not int or type(t) is not int or t<0:
            raise ValueError("invalid evidence row")
    for role,v,r,t in votes:
        if role not in ROLES or v not in VOTES or type(r) is not int or type(t) is not int or t<0:
            raise ValueError("invalid opinion row")

def scan(rev,tick,decl,evidence,votes):
    validate(rev,tick,decl,evidence,votes)
    if not decl:
        return "declaration-absent"
    bounds=[]
    for key in KEYS:
        ts=[t for k,r,t in evidence if k==key and r==rev and t<=tick]
        if not ts:
            return "evidence-missing"
        bounds.append(max(ts))
    witnessed=[]
    for role in ROLES:
        eligible=[v for a,v,r,t in votes if a==role and r==rev and max(bounds)<=t<=tick]
        if not eligible:
            continue
        if "disagree" in eligible:
            return "disputed"
        witnessed.append(role)
    return "receipt" if len(witnessed)==len(ROLES) else "review-pending"

def sets(rev,tick,decl,evidence,votes):
    validate(rev,tick,decl,evidence,votes)
    if not decl:
        return "declaration-absent"
    points={k:max((t for a,r,t in evidence if a==k and r==rev and t<=tick),default=-1) for k in KEYS}
    if -1 in points.values():
        return "evidence-missing"
    selected={ (a,v) for a,v,r,t in votes if r==rev and max(points.values())<=t<=tick}
    if selected & set(product(ROLES,("disagree",))):
        return "disputed"
    return "receipt" if set(product(ROLES,("agree",)))<=selected else "review-pending"

def check(a,b):
    if a!=b:
        raise ValueError(f"paper verdict mismatch: {a!r} vs {b!r}")

def main():
    ev=tuple(product(KEYS,(1,2),(2,7)))
    vt=tuple(product(ROLES,VOTES,(1,2),(1,2,8)))
    count=0
    for e1,e2,v1,v2,flag in product((*ev,None),(*ev,None),(*vt,None),(*vt,None),(False,True)):
        e=[x for x in (e1,e2) if x is not None]
        v=[x for x in (v1,v2) if x is not None]
        check(scan(1,5,flag,e,v),sets(1,5,flag,list(reversed(e)),list(reversed(v))))
        count+=1
    evidence=[(k,1,2) for k in KEYS]
    both=[(a,"agree",1,3) for a in ROLES]
    named=[
        (True,evidence,both,"receipt"),
        (False,evidence,both,"declaration-absent"),
        (True,evidence[:1],both,"evidence-missing"),
        (True,[(k,2,2) for k in KEYS],both,"evidence-missing"),
        (True,evidence,both[:1],"review-pending"),
        (True,evidence,both+[(ROLES[0],"disagree",1,4)],"disputed"),
        (True,evidence+[(KEYS[0],1,4)],both,"review-pending"),
        (True,evidence,both+[(ROLES[0],"disagree",1,8)],"receipt"),
    ]
    for f in (scan,sets):
        for d,e,v,result in named:
            check(f(1,5,d,e,v),result)
        for d,e,v in ((1,[],[]),(True,[("unknown",1,2)],[]),(True,[],[("other","agree",1,2)])):
            try:
                f(1,5,d,e,v)
            except ValueError:
                continue
            raise ValueError("format control accepted")
    print("paired paper decisions",count)
    print("named cases",len(named),"format controls",3)

if __name__=="__main__":
    main()
