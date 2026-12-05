"""Paper archive, not a battery or a sensor model."""
from itertools import product

WANTED=('cell-A','era-1')
KEYS=tuple(product(range(2),('env','use')))

def classify(values):
    if not values:
        return 'unknown'
    if len(values)>1:
        return 'conflict'
    return next(iter(values))

def scan(rows):
    found={k:set() for k in KEYS}
    for sample,era,window,kind,valid,val in rows:
        if (sample,era)==WANTED and (window,kind) in found and valid and val!='?':
            found[window,kind].add(val)
    return tuple(classify(found[k]) for k in KEYS)

def reference(rows):
    result=[]
    for w,k in KEYS:
        vals=[x[5] for x in rows if x[0]==WANTED[0] and x[1]==WANTED[1]
              and x[2]==w and x[3]==k and x[4] and x[5]!='?']
        result.append('unknown' if not vals else 'conflict' if any(v!=vals[0] for v in vals) else vals[0])
    return tuple(result)

def main():
    a=('cell-A','era-1',0,'env',True,'alpha')
    b=('cell-A','era-1',0,'use',True,'beta')
    c=('cell-A','era-1',1,'env',True,'beta')
    d=('cell-A','era-1',1,'use',True,'alpha')
    u='unknown'
    cases=[
        ((),(u,u,u,u)),
        ((a,b,c,d),('alpha','beta','beta','alpha')),
        ((a,a,b),('alpha','beta',u,u)),
        ((a,(*a[:-1],'beta')),('conflict',u,u,u)),
        ((('cell-B',*a[1:]),),(u,u,u,u)),
        ((('cell-A','era-2',*b[2:]),),(u,u,u,u)),
        (((*a[:4],False,'alpha'),b),(u,'beta',u,u)),
        (((*d[:-1],'?'),), (u,u,u,u)),
    ]
    for rows,want in cases:
        if scan(rows)!=want or reference(rows)!=want:
            raise RuntimeError(rows)
    vals=tuple(product(('cell-A','cell-B'),('era-1','era-2'),range(2),('env','use'),(False,True),('alpha','beta','?')))
    count=0
    for rows in product(vals,repeat=2):
        if scan(rows)!=reference(rows):
            raise RuntimeError(rows)
        count+=1
    print(f'anchors=8 checks={count} no_io=true')
if __name__=='__main__':
    main()
