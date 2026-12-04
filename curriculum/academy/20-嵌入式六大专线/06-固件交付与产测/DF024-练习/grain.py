"""Static comparison of paper-only covers, no device I/O or operations."""
from itertools import product

def inspect(start,end,low,high,grain,origin):
    fields=(start,end,low,high,grain,origin)
    if any(type(v) is not int for v in fields) or grain<=0 or not low<=start<end<=high:
        return "INVALID",None
    a=origin+((start-origin)//grain)*grain
    b=origin+((end-origin+grain-1)//grain)*grain
    margins=(start-a,b-end,a-low,high-b)
    return ("WITHIN" if min(margins[2:])>=0 else "CROSSES"),(a,b,*margins)

def check(a,b):
    if a!=b:
        raise AssertionError((a,b))
cases=(
    ((4,8,4,8,4,0),("WITHIN",(4,8,0,0,0,0))),
    ((5,7,4,8,4,0),("WITHIN",(4,8,1,1,0,0))),
    ((5,7,5,8,4,0),("CROSSES",(4,8,1,1,-1,0))),
    ((5,7,4,7,4,0),("CROSSES",(4,8,1,1,0,-1))),
    ((5,9,4,12,4,0),("WITHIN",(4,12,1,3,0,0))),
    ((5,9,4,12,4,1),("WITHIN",(5,9,0,0,1,3))),
    ((4,4,4,8,4,0),("INVALID",None)),
    ((4,8,4,8,0,0),("INVALID",None)),
    ((4,9,4,8,4,0),("INVALID",None)),
)
for i,(args,want) in enumerate(cases,1):
    check(inspect(*args),want)
    print(i,*want)

count=0
for lo,hi,s,e,g,o in product(range(-1,4),range(5,10),range(2,8),range(3,9),
                            range(1,5),range(-2,3)):
    if not lo<=s<e<=hi:
        continue
    touched=set(range(s,e))
    cells=[set(range(o+j*g,o+(j+1)*g)) for j in range(-32,32)]
    covered=set().union(*(cell for cell in cells if cell&touched))
    a,b=min(covered),max(covered)+1
    check(inspect(s,e,lo,hi,g,o),
          ("WITHIN" if covered<=set(range(lo,hi)) else "CROSSES",
           (a,b,s-a,b-e,a-lo,hi-b)))
    count+=1
print(f"PASS {len(cases)} fixed, {count} independent")
