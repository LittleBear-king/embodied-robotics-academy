"""Handoff evidence router. Literal synthetic rows in typed scopes."""
from itertools import product

TARGETS=(('bench','v1','steady'),('outdoor','v1','steady'),('outdoor','v1','recover'))

def assess(rows, target):
    votes={value for env,version,phase,usable,value in rows
           if usable and (env,version,phase)==target and value in ('yes','no')}
    return {frozenset():'pending',frozenset({'yes'}):'pass',
            frozenset({'no'}):'fail',frozenset({'yes','no'}):'conflict'}[frozenset(votes)]

def oracle(rows,target):
    good=bad=0
    for row in rows:
        env,version,phase,usable,value=row
        if not usable or env!=target[0] or version!=target[1] or phase!=target[2]:
            continue
        if value=='yes':
            good+=1
        elif value=='no':
            bad+=1
    if good and bad:
        return 'conflict'
    if good:
        return 'pass'
    if bad:
        return 'fail'
    return 'pending'

def main():
    a=('bench','v1','steady',True,'yes')
    b=('outdoor','v1','steady',True,'yes')
    c=('outdoor','v1','recover',True,'no')
    d=('outdoor','v1','steady',True,'no')
    cases=[
        ((),('pending','pending','pending')),
        ((a,),('pass','pending','pending')),
        ((a,b,c),('pass','pass','fail')),
        ((a,b,d),('pass','conflict','pending')),
        ((a,('outdoor','v2','steady',True,'yes')),('pass','pending','pending')),
        ((a,('outdoor','v1','steady',False,'yes')),('pass','pending','pending')),
        ((a,('outdoor','v1','steady',True,'skip')),('pass','pending','pending')),
        ((a,a,d),('pass','fail','pending')),
    ]
    for rows,want in cases:
        if tuple(assess(rows,t) for t in TARGETS)!=want or tuple(oracle(rows,t) for t in TARGETS)!=want:
            raise RuntimeError(rows)
    pool=tuple(product(('bench','outdoor'),('v1','v2'),('steady','recover'),(False,True),('yes','no','skip')))
    checked=0
    for rows in product(pool,repeat=3):
        for t in TARGETS:
            if assess(rows,t)!=oracle(rows,t):
                raise RuntimeError((rows,t))
            checked+=1
    print(f'anchors={len(cases)} scoped_comparisons={checked} no_io=true')
if __name__=='__main__':
    main()
