from itertools import product

CONTRACT = {"A": ("I",3,6), "B": ("I",6,8), "C": ("II",3,6)}
CARDS = {
    "opening": ("I","A",3,0),
    "closing": ("I","A",6,0),
    "earlier": ("I","A",2,0),
    "new_era": ("II","C",3,1),
    "old_era": ("I","C",4,1),
    "unknown_card": ("I","D",3,1),
    "future_origin": ("I","B",6,7),
    "outside_window": ("I","B",9,0),
}


def need(test, reason):
    if not test:
        raise ValueError(reason)


def anote(row):
    era,key,mark,origin=row
    need(type(mark) is int and type(origin) is int and min(mark,origin)>=0,"invalid marks")
    if key not in CONTRACT:
        return "unbound"
    expected,lo,hi=CONTRACT[key]
    if era!=expected:
        return "era mismatch"
    if origin>mark:
        return "order contradiction"
    if mark<lo:
        return "before"
    if mark>=hi:
        return "expired"
    return "in-window"


def reference(row):
    era,key,mark,origin=row
    match=next(((e,range(lo,hi)) for k,(e,lo,hi) in CONTRACT.items() if k==key),None)
    if match is None:
        return "unbound"
    e,s=match
    rules=((era!=e,"era mismatch"),(mark<origin,"order contradiction"),
           (mark in s,"in-window"),(mark<s.start,"before"))
    return next((v for p,v in rules if p),"expired")


def main():
    wanted=("in-window","expired","before","in-window","era mismatch","unbound",
            "order contradiction","expired")
    for (name,row), value in zip(CARDS.items(),wanted):
        observed=anote(row)
        need(observed == value == reference(row),"hand row")
        print(name,observed)
    for row in product(("I","II"),("A","B","C","D"),range(10),range(10)):
        need(anote(row)==reference(row),"window set")
    for row in (("I","A",-1,0),("I","A",True,0),("I","A",3,FLOAT)):
        try:
            anote(row)
        except ValueError as exc:
            need(str(exc)=="invalid marks","wrong reason")
        else:
            raise ValueError("invalid mark accepted")
    need(anote(("I","A",6,1))=="expired" and anote(("I","B",6,1))=="in-window","adjacent")
    print("800 paper rows; 8 hand rows; 4 controls")


FLOAT=1.0
if __name__=="__main__":
    main()
