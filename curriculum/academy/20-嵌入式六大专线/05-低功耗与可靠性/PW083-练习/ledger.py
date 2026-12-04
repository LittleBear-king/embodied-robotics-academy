"""Synthetic record completeness. Fixed local fixtures only."""
from itertools import product

SCOPE='A'
IDS=(0,1,2)
def scan(fence,rows):
    if not fence:
        return 'unknown',()
    buckets={i:set() for i in IDS}
    for era,i,valid,value in rows:
        if era==SCOPE and valid and i in buckets:
            buckets[i].add(value)
    gaps=tuple(i for i,values in buckets.items() if not values)
    conflict=any(len(values)>1 for values in buckets.values())
    return ('conflict' if conflict else 'partial' if gaps else 'complete'),gaps

def oracle(fence,rows):
    if not fence:
        return 'unknown',()
    applicable=tuple(row for row in rows if row[0]==SCOPE and row[2] and row[1] in IDS)
    gaps=tuple(i for i in IDS if not any(row[1]==i for row in applicable))
    if any(a[1]==b[1] and a[3]!=b[3] for a in applicable for b in applicable):
        return 'conflict',gaps
    return ('partial' if gaps else 'complete'),gaps

def main():
    a=('A',0,True,'red'); b=('A',1,True,'red'); c=('A',2,True,'blue')
    anchors=[
        (False,(a,b,c),('unknown',())),
        (True,(),('partial',(0,1,2))),
        (True,(a,b,c),('complete',())),
        (True,(a,c,('B',1,True,'red')),('partial',(1,))),
        (True,(a,c,('A',1,False,'red')),('partial',(1,))),
        (True,(a,a,b,c),('complete',())),
        (True,(a,b,('A',1,True,'blue')),('conflict',(2,))),
        (True,(a,b,c,('A',3,True,'blue')),('complete',())),
    ]
    for fence,rows,want in anchors:
        if scan(fence,rows)!=want or oracle(fence,rows)!=want:
            raise RuntimeError((fence,rows))
    pool=tuple(product(('A','B'),range(4),(False,True),('red','blue')))
    checked=0
    for rows in product(pool,repeat=3):
        for fence in (False,True):
            if scan(fence,rows)!=oracle(fence,rows):
                raise RuntimeError(rows)
            checked+=1
    print(f'anchors={len(anchors)} checks={checked} no_io=true')
if __name__=='__main__':
    main()
