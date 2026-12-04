from itertools import product

def proposed(budget, want_a, want_b):
    a=min(want_a,budget//3)
    return a,min(want_b,(budget-3*a)//2)

def independent(budget, want_a, want_b):
    return max((a,b) for a,b in product(range(want_a+1),range(want_b+1))
               if 3*a+2*b<=budget)

def check(b,a,c,want=None):
    result=proposed(b,a,c)
    expected=independent(b,a,c)
    if result!=expected or (want is not None and result!=want):
        raise RuntimeError((b,a,c,result,expected,want))
    return result

def mutant_count(b,a,c):
    # Alternative classroom requirement: maximize total pieces.
    return max(((x+y,x,y) for x,y in product(range(a+1),range(c+1))
                if 3*x+2*y<=b))[1:]

def mutant_swap(b,a,c):
    return max(((y,x) for x,y in product(range(a+1),range(c+1))
                if 3*x+2*y<=b))[::-1]

def mutant_strict(b,a,c):
    return max(((x,y) for x,y in product(range(a+1),range(c+1))
                if 3*x+2*y<b),default=(0,0))

def main():
    cases=(
       (0,9,9,(0,0)),
       (2,1,1,(0,1)),
       (3,1,1,(1,0)),
       (4,1,2,(1,0)),
       (5,1,2,(1,1)),
       (6,3,4,(2,0)),
       (7,1,4,(1,2)),
       (20,1,2,(1,2)),
       (4,0,4,(0,2)),
    )
    for i,(s,a,b,w) in enumerate(cases,1):
        print(i,s,a,b,*check(s,a,b,w))
    for f in (mutant_count,mutant_swap,mutant_strict):
        bad=tuple(i for i,(s,a,b,w) in enumerate(cases,1) if f(s,a,b)!=w)
        if not bad:
            raise RuntimeError(('insensitive anchors',f.__name__))
        print(f.__name__,bad)
    count=0
    for s,a,b in product(range(31),range(13),range(13)):
        x,y=check(s,a,b)
        if not (0<=x<=a and 0<=y<=b and 3*x+2*y<=s):
            raise RuntimeError(('infeasible',s,a,b,x,y))
        count+=1
    print('grid',count,'lexicographic rule; paper counters only')
if __name__=='__main__':
    main()
