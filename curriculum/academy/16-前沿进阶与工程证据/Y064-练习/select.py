"""Paper checkpoint IDs and invented values. No actual checkpoint or data."""
from fractions import Fraction as Q
from itertools import product

# name, gains over paired reference, intervals of two old-task harms, paper cost
ROWS = (('baseline',(0,0),((0,0),(0,0)),1),
        ('early',(2,1),((0,1),(0,1)),2),
        ('middle',(4,3),((0,1),(2,2)),2),
        ('late',(8,7),((0,1),None),2),
        ('tied',(1,2),((0,1),(0,1)),3))

def must(ok,info):
    if not ok:
        raise RuntimeError(info)

def status(bounds,limit):
    known=[p for p in bounds if p is not None]
    if any(lo>limit for lo,hi in known):
        return 'FAIL'
    if len(known)<len(bounds) or any(hi>limit for lo,hi in known):
        return 'UNKNOWN'
    return 'PASS'

def oracle(bounds,limit):
    worlds=product(*(range(-2,4) if p is None else
                    range(p[0],p[1]+1) for p in bounds))
    flags={all(x<=limit for x in w) for w in worlds}
    # A missing field never demonstrates a pass, even when finite test
    # worlds happen to contain only acceptable values.
    if flags=={False}:
        return 'FAIL'
    if flags=={True} and all(p is not None for p in bounds):
        return 'PASS'
    return 'UNKNOWN'

def main():
    must(tuple(status(r[2],1) for r in ROWS)==
         ('PASS','PASS','FAIL','UNKNOWN','PASS'),'anchor gates')
    winner=min((r for r in ROWS if status(r[2],1)=='PASS'),
               key=lambda r:(-sum(r[1]),r[3],r[0]))
    must(winner[0]=='early','tie resolved by cost')
    options=(None,)+tuple((lo,hi) for lo in range(-2,4)
                          for hi in range(lo,4))
    cases=0
    for bounds in product(options,repeat=3):
        for limit in range(-1,3):
            must(status(bounds,limit)==oracle(bounds,limit),(bounds,limit))
            cases+=1
    must(cases==42592,cases)
    for m in range(1,9):
        maxima=[max(errs) for errs in product((-1,1),repeat=m)]
        must(Q(sum(maxima),len(maxima))==1-Q(1,2**(m-1)),m)
    pairs=[]
    for dev in product((-1,1),repeat=3):
        k=max(range(3),key=lambda i:(dev[i],-i))
        for audit in product((-1,1),repeat=3):
            pairs.append((dev[k],audit[k]))
    must((Q(sum(x for x,y in pairs),len(pairs)),
          Q(sum(y for x,y in pairs),len(pairs)))==(Q(3,4),0),'bias')
    print('early selected; middle FAIL; late UNKNOWN; tied costs more')
    print('three equal candidates: selected dev mean 3/4; independent audit mean 0')
    print(f'independent interval world comparisons={cases}; audit pairs={len(pairs)}')

if __name__=='__main__':
    main()
