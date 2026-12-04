"""Synthetic report classification; no device, simulator or data source."""
from itertools import product

def audit(modeled,run,rows):
    if not modeled:
        return 'unmodeled'
    if not run:
        return 'not-run'
    valid={r for source,r in rows if source=='matching' and r in ('supports','opposes')}
    return {frozenset():'no-evidence',frozenset({'supports'}):'supports',
            frozenset({'opposes'}):'opposes',
            frozenset({'supports','opposes'}):'conflict'}[frozenset(valid)]

def independent(modeled,run,rows):
    if modeled and run:
        yes=sum(s=='matching' and r=='supports' for s,r in rows)
        no=sum(s=='matching' and r=='opposes' for s,r in rows)
        return 'conflict' if yes and no else 'supports' if yes else 'opposes' if no else 'no-evidence'
    return 'not-run' if modeled else 'unmodeled'

def main():
    y=('matching','supports')
    n=('matching','opposes')
    stale=('stale','supports')
    blank=('matching','unknown')
    anchors=[
        (False,True,(y,),'unmodeled'),
        (True,False,(y,),'not-run'),
        (True,True,(),'no-evidence'),
        (True,True,(stale,blank),'no-evidence'),
        (True,True,(y,y,stale),'supports'),
        (True,True,(n,stale),'opposes'),
        (True,True,(y,n),'conflict'),
        (True,True,(blank,n,y),'conflict'),
    ]
    for m,r,x,z in anchors:
        if audit(m,r,x)!=z or independent(m,r,x)!=z:
            raise RuntimeError((m,r,x))
    pool=tuple(product(('matching','stale'),('supports','opposes','unknown')))
    count=0
    for n in range(5):
        for rows in product(pool,repeat=n):
            for m,r in product((False,True),repeat=2):
                if audit(m,r,rows)!=independent(m,r,rows):
                    raise RuntimeError((m,r,rows))
                count+=1
    print(f'anchors=8 checks={count} no_io=true')
if __name__=='__main__':
    main()
