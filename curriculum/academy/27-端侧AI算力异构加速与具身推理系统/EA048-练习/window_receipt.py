from fractions import Fraction as F
from itertools import product

BASE=((3,7),(4,6))
CARDS={
    "inside":((4,F(11,2)),BASE,"eligible"),
    "at_open":((4,4),BASE,"eligible"),
    "at_close":((6,6),BASE,"expired"),
    "touch_open":((3,4),BASE,"uncertain"),
    "touch_close":((5,6),BASE,"uncertain"),
    "span":((3,7),BASE,"uncertain"),
    "too_early":((2,3),BASE,"early"),
    "no_joint_window":((4,4),((2,4),(4,6)),"incompatible"),
}


def need(test,label):
    if not test:
        raise ValueError(label)


def review(interval,windows):
    a,b=interval
    need(a<=b,"reversed estimate")
    need(bool(windows) and all(l<h for l,h in windows),"invalid declaration")
    lo=max(l for l,h in windows)
    hi=min(h for l,h in windows)
    if lo>=hi:
        return "incompatible"
    if b<lo:
        return "early"
    if a>=hi:
        return "expired"
    if lo<=a and b<hi:
        return "eligible"
    return "uncertain"


def independent(interval,windows):
    a,b=interval
    edge=sorted({F(a),F(b)}|{F(x) for span in windows for x in span})
    candidates=edge+[(l+r)/2 for l,r in zip(edge,edge[1:])]
    valid=lambda t: all(t in range(l,r) for l,r in windows) if t.denominator==1 else all(l<=t<r for l,r in windows)
    accessible=[t for t in candidates if valid(t)]
    if not accessible:
        return "incompatible"
    yes=[valid(t) for t in candidates if a<=t<=b]
    if all(yes):
        return "eligible"
    if any(yes):
        return "uncertain"
    return "early" if b<min(accessible) else "expired"


def main():
    for key,(stamp,windows,expected) in CARDS.items():
        found=review(stamp,windows)
        need(found==expected==independent(stamp,windows),"hand row")
        print(key,found)
    pts=[F(i,2) for i in range(15)]
    w=((1,3),(2,5),(4,6),(5,7))
    count=0
    for i,a in enumerate(pts):
        for b in pts[i:]:
            for pair in product(w,repeat=2):
                need(review((a,b),pair)==independent((a,b),pair),"enumeration")
                count+=1
    for pair,ws,label in (((3,2),BASE,"reversed estimate"),
                          ((5,5),((4,4),),"invalid declaration")):
        try:
            review(pair,ws)
        except ValueError as exc:
            need(str(exc)==label,"wrong reason")
        else:
            raise ValueError("bad input accepted")
    need(review((5,6),BASE)=="uncertain","closed observation")
    print(f"{count} independent interval checks; 8 hand rows; 3 controls")


if __name__=="__main__":
    main()
