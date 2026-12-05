from fractions import Fraction as F
from itertools import product

def interval(steps, gamma):
    return tuple(sum((gamma**i*v[j] for i,v in enumerate(steps)),F(0)) for j in (0,1))

def difference(a,b,g):
    al,ah=interval(a,g)
    bl,bh=interval(b,g)
    return al-bh,ah-bl

def corner_witness(a,b,g):
    vals=[]
    for slots in product(*(tuple(set(v)) for v in a+b)):
        x=F(0)
        for value in reversed(slots[:len(a)]):
            x=value+x*g
        y=F(0)
        for value in reversed(slots[len(a):]):
            y=value+y*g
        vals.append(x-y)
    return min(vals),max(vals)

def result(bounds, label, comparable=True):
    if not comparable:
        return "out-of-contract"
    if label=="?":
        return "no-label"
    lo,hi=bounds
    r = "+" if lo>0 else "-" if hi<0 else "=" if lo==hi==0 else "?"
    if r=="?":
        return "indeterminate"
    if label==r:
        return "agreement"
    if label=="=" or r=="=":
        return "tie-discrepancy"
    return "opposed"

def result_witness(bounds,label):
    lo,hi=bounds
    signs=set()
    if lo<0: signs.add("-")
    if hi>0: signs.add("+")
    if lo<=0<=hi: signs.add("=")
    if label=="?": return "no-label"
    if len(signs)>1: return "indeterminate"
    s,=signs
    categories={("+","-"):"opposed",("-","+"):"opposed",
                ("=","+"):"tie-discrepancy",("=","-"):"tie-discrepancy",
                ("+","="):"tie-discrepancy",("-","="):"tie-discrepancy"}
    return categories.get((label,s),"agreement")

def require(ok, reason):
    if not ok: raise SystemExit(reason)

def main():
    a=((0,0),(4,4))
    b=((3,3),(0,0))
    d=[difference(a,b,g) for g in (F(1,2),F(3,4),F(1))]
    require(d==[(-1,-1),(0,0),(1,1)],"paper delta")
    kinds=[result(x,"+") for x in d]
    require(kinds==["opposed","tie-discrepancy","agreement"],"paper taxonomy")
    pending=difference(a+((-2,2),), b+((0,0),), F(3,4))
    require(pending==(F(-9,8),F(9,8)) and result(pending,"+")=="indeterminate","tail bound")
    require(result((1,1),"?",False)=="out-of-contract","join takes precedence")
    iv=((-1,-1),(-1,0),(-1,1),(0,0),(0,1),(1,1))
    n=0
    for a0,a1,b0,b1 in product(iv,repeat=4):
        for g in (F(0),F(1,4),F(1,2),F(3,4),F(1)):
            x=difference((a0,a1),(b0,b1),g)
            require(x==corner_witness((a0,a1),(b0,b1),g), "interval mismatch")
            for label in "+-=?":
                require(result(x,label)==result_witness(x,label), "classification mismatch")
            n+=1
    print("delta",d,"statuses",kinds)
    print("unknown tail",pending,"status",result(pending,"+"))
    print("independent",n,"return intervals and",4*n,"label comparisons")
if __name__=="__main__":
    main()
