from fractions import Fraction
from itertools import product

DOM = ("L","H")
COLOR = ("blue","gold")
ALPH = ("Y","N","?")

def aggregate(rows, color, weights):
    lo = hi = Fraction(0)
    for layer, w in zip(DOM, weights):
        vals = [v for h,c,v in rows if h==layer and c==color]
        if not vals:
            return None
        lo += w*Fraction(vals.count("Y"),len(vals))
        hi += w*Fraction(len(vals)-vals.count("N"),len(vals))
    return lo,hi

def explicit(rows, color, weights):
    groups=[tuple(v for h,c,v in rows if (h,c)==(layer,color)) for layer in DOM]
    if not all(groups):
        return None
    bounds=[]
    switches=sum(v=="?" for group in groups for v in group)
    for values in product((0,1),repeat=switches):
        it=iter(values)
        score=Fraction(0)
        for group,w in zip(groups,weights):
            bits=[next(it) if v=="?" else int(v=="Y") for v in group]
            score+=w*Fraction(sum(bits),len(bits))
        bounds.append(score)
    return min(bounds),max(bounds)

def global_rate(rows,color):
    values=[v for _,c,v in rows if c==color]
    return Fraction(values.count("Y"),len(values))

def main():
    checked=0
    frame=tuple((h,c) for h,c in product(DOM,COLOR) for _ in range(2))
    weights=((Fraction(1,2),Fraction(1,2)),(Fraction(1,4),Fraction(3,4)))
    for x in product(ALPH,repeat=len(frame)):
        rows=tuple((h,c,v) for (h,c),v in zip(frame,x))
        for color,w in product(COLOR,weights):
            if aggregate(rows,color,w)!=explicit(rows,color,w):
                raise RuntimeError("bounds mismatch")
            checked+=1
    simpson=(("L","blue","N"),)+ (("L","gold","Y"),)*2+(("L","gold","N"),)*6+(
        ("H","blue","Y"),)*6+(("H","blue","N"),)*2+(("H","gold","Y"),)
    w=weights[0]
    if tuple(global_rate(simpson,c) for c in COLOR)!=(Fraction(2,3),Fraction(1,3)):
        raise RuntimeError("raw comparison")
    if tuple(aggregate(simpson,c,w)[0] for c in COLOR)!=(Fraction(3,8),Fraction(5,8)):
        raise RuntimeError("standardized comparison")
    cases=[
        (simpson,"blue",(Fraction(3,8),Fraction(3,8))),
        ((("H","blue","Y"),),"blue",None),
        ((("L","blue","?"),("H","blue","Y")),"blue",(Fraction(1,2),Fraction(1))),
        ((("L","blue","Y"),("H","blue","N")),"blue",(Fraction(1,2),Fraction(1,2))),
        ((("L","blue","N"),("H","blue","Y")),"blue",(Fraction(1,2),Fraction(1,2))),
    ]
    for rows,c,value in cases:
        if aggregate(rows,c,w)!=value or explicit(rows,c,w)!=value:
            raise RuntimeError("named example")
    print(f"ledgers=6561 comparisons={checked} named=7")

if __name__ == "__main__":
    main()
