from fractions import Fraction as F
from itertools import product

def contrast(cells):
    m00,m01,m10,m11=cells
    solo=m10-m00
    other=m11-m01
    return solo,other,other-solo,F(solo+other,2)

def witness(cells):
    sums={coord:v for coord,v in zip(product((0,1),repeat=2),cells)}
    endpoints=[sum((2*i-1)*v for (i,k),v in sums.items() if k==j) for j in range(2)]
    interaction=sum((2*i-1)*(2*j-1)*v for (i,j),v in sums.items())
    main=F(sum((2*i-1)*v for (i,j),v in sums.items()),2)
    return *endpoints,interaction,main

def delta(acc):
    weights=sum(w for w,a,b in acc)
    return F(sum(w*(b-a) for w,a,b in acc),weights)

def require(ok,why):
    if not ok: raise SystemExit(why)

def main():
    lesson=(8,5,6,7)
    d=contrast(lesson)
    require(d==(-2,2,4,0),"paper interaction")
    roots=((3,8,6),(1,2,4))
    micro=delta(roots)
    macro=delta(tuple((1,a,b) for _,a,b in roots))
    require((micro,macro)==(F(-1),0),"paper micro vs macro")
    matched=((8,6),(2,None),(None,4))
    good=[b-a for a,b in matched if a is not None and b is not None]
    require(good==[-2],"paired eligibility")
    counts=0
    for cells in product(range(-4,5),repeat=4):
        require(contrast(cells)==witness(cells),"contrast witness")
        counts+=1
    print("cell scores",lesson,"conditional effects, interaction, marginal",d)
    print("paper root micro,macro",micro,macro,"matched",len(good),"of",len(matched))
    print("independent factorial tables",counts)
if __name__=="__main__":
    main()
