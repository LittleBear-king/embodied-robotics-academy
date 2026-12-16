from fractions import Fraction as F
from itertools import product


def need(ok,label):
    if not ok:
        raise ValueError(label)


def radical(d,r,s):
    need(d>=0 and r>0 and s>0,"nonnegative separation and positive toy radii")
    if d==0:
        return ("coincident" if r==s else "none",None,None)
    x = (r*r-s*s+d*d)/(2*d)
    q = r*r-x*x
    return ("two" if q>0 else "one" if q==0 else "none",x,q)


def by_inequality(d,r,s):
    if d == 0:
        return "coincident" if r==s else "none"
    if d>r+s or d<abs(r-s):
        return "none"
    return "one" if d in (r+s,abs(r-s)) else "two"


def main():
    n = 0
    for d,r,s in product(range(13),range(1,6),range(1,6)):
        d,r,s = map(F,(d,r,s))
        tag,x,q = radical(d,r,s)
        need(tag == by_inequality(d,r,s),"classification by distinct argument")
        if d:
            need(q*4*d*d == ((r+s)**2-d*d)*(d*d-(r-s)**2),"factorization")
        n += 1
    for d,r,s,expected in (
        (6,5,5,{(3,4),(3,-4)}),
        (3,4,5,{(0,4),(0,-4)}),
        (10,5,5,{(5,0)}),
        (2,5,3,{(5,0)}),
        (12,5,5,set()),
    ):
        tag,x,q = radical(F(d),F(r),F(s))
        manual={p for p in product(range(-5,6),repeat=2)
                if p[0]**2+p[1]**2==r*r and (p[0]-d)**2+p[1]**2==s*s}
        need(manual==expected,"fixed integer witness set")
        need(all(a==x and b*b==q for a,b in manual),"direct versus eliminated witnesses")
        need(tag == ("two" if len(expected)==2 else "one" if expected else "none"),"fixed branch labels")
    try:
        radical(F(1),F(0),F(2))
    except ValueError:
        pass
    else:
        raise RuntimeError("invalid radius accepted")
    print("exact classification checks:",n)
    print("independent integer witness fixtures: 5")
    print("mirror branches, tangencies, coincident centers and invalid radius: OK")


if __name__=="__main__":
    main()
