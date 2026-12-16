"""Two-number paper worksheet. No device, controller, or model."""
from fractions import Fraction as F

HARD = (1,1)
SEED = (F(2),F(2))
DIRECTION = (1,-1)
CASES = (
    ("independent_difference",(1,-1),2,"achievable",(3,1)),
    ("same_sum",(1,1),4,"automatic",None),
    ("conflicting_sum",(1,1),6,"incompatible",None),
    ("same_sum_scaled",(2,2),8,"automatic",None),
    ("difference_fraction",(1,-1),F(1,2),"achievable",(F(9,4),F(7,4))),
)


def insist(ok,label):
    if not ok:
        raise RuntimeError(label)


def dot(a,b):
    return sum(a_i*b_i for a_i,b_i in zip(a,b,strict=True))


def solve(row,target):
    offset=target-dot(row,SEED)
    sensitivity=dot(row,DIRECTION)
    if sensitivity==0:
        return ("automatic" if offset==0 else "incompatible"),None
    t=offset/sensitivity
    return "achievable",tuple(x+t*d for x,d in zip(SEED,DIRECTION,strict=True))


def grid(row,target):
    samples=[(F(2)+F(t,4),F(2)-F(t,4)) for t in range(-8,9)]
    return tuple(x for x in samples if dot(HARD,x)==4 and dot(row,x)==target)


def main():
    insist(dot(HARD,SEED)==4 and dot(HARD,DIRECTION)==0,"null witness")
    for label,row,target,expected,point in CASES:
        tag,candidate=solve(row,target)
        found=grid(row,target)
        insist((tag,candidate)==(expected,point),label)
        if candidate is not None:
            insist(found==(candidate,), "grid vs analytic")
            insist(dot(HARD,candidate)==4 and dot(row,candidate)==target,"direct substitution")
        else:
            insist(bool(found)==(tag=="automatic"), "grid classification")
        print(label,tag,"quarter_grid_count="+str(len(found)))
    tag,candidate=solve((1,-1),F(1,3))
    insist(tag=="achievable" and candidate==(F(13,6),F(11,6)) and not grid((1,-1),F(1,3)),
           "finite grid cannot refute exact witness")
    insist((F(5)-4)**2+(F(5)-6)**2==2 and F(5)!=4, "compromise violates exact primary")
    print("checks=hard_null,secondary_sensitivity,substitution,grid_blind_spot,compromise_not_exact")


if __name__ == "__main__":
    main()
