from fractions import Fraction as F
from itertools import product

MAP = {("paper", "I"): (F(2), F(100), F(1)),
       ("paper", "II"): (F(3,2), F(60), F(2))}
HOST = ("desk","I")
CARDS = {
    "separate": (("paper","I",4),("desk","I",111),(2,4),"after"),
    "touch": (("paper","I",4),("desk","I",109),(0,2),"overlap"),
    "inverted": (("paper","I",4),("desk","I",106),(-3,-1),"before"),
    "second_era": (("paper","II",4),("desk","I",70),(2,6),"after"),
    "identity": (("desk","I",60),("desk","I",60),(0,0),"overlap"),
}


def need(test, label):
    if not test:
        raise ValueError(label)


def mapped(ev):
    name, era, x = ev
    if (name,era)==HOST:
        return F(x), F(x)
    need((name,era) in MAP,"mapping absent")
    a,b,u=MAP[name,era]
    return a*x+b-u,a*x+b+u


def difference(a, b):
    alo,ahi=mapped(a)
    blo,bhi=mapped(b)
    return blo-ahi,bhi-alo


def status(d):
    return "after" if d[0]>0 else "before" if d[1]<0 else "overlap"


def residence(begin,end):
    need(begin[:2]==end[:2]==HOST,"not one desk era")
    need(end[2]>=begin[2],"invalid local order")
    return end[2]-begin[2]


def main():
    for key,(a,b,expected,word) in CARDS.items():
        d=difference(a,b)
        need(d==expected and status(d)==word,"hand row")
        print(key,*(str(t) for t in d),word)
    for era,x,h in product(("I","II"),range(9),range(41,121)):
        a=("paper",era,x)
        d=difference(a,("desk","I",h))
        k,b,u=MAP["paper",era]
        witness=[F(h)-(k*x+b+j*u) for j in (-1,0,1)]
        need(d==(min(witness),max(witness)), "endpoint check")
    need(residence(("desk","I",110),("desk","I",115))==5,"local residence")
    for ev, label in ((("paper","old",4),"mapping absent"),
                      (("desk","II",4),"mapping absent")):
        try:
            mapped(ev)
        except ValueError as exc:
            need(str(exc)==label,"wrong reason")
        else:
            raise ValueError("bad namespace accepted")
    try:
        residence(("desk","I",115),("desk","I",110))
    except ValueError as exc:
        need(str(exc)=="invalid local order","wrong reason")
    else:
        raise ValueError("reverse order accepted")
    print("1440 interval probes; 5 hand rows; 4 controls")


if __name__ == "__main__":
    main()
