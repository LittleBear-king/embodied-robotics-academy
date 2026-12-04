from itertools import product

CAPS = {'stub':{'order'}, 'sim':{'order','ticks'},
        'board':{'order','ticks','physical'}}
def primary(claim,rows):
    admitted=[]
    for variant,window,env,result in rows:
        if claim not in CAPS[env] or variant!='v2' or window!=8:
            continue
        admitted.append(result)
    if 'pass' in admitted and 'fail' in admitted:
        return 'conflicting',len(admitted)
    if 'fail' in admitted:
        return 'failed',len(admitted)
    if 'pass' in admitted:
        return 'covered',len(admitted)
    return 'not-demonstrated',len(admitted)

def second(claim,rows):
    routes={'order':('stub','sim','board'),'ticks':('sim','board'),
            'physical':('board',)}
    selected=[r for v,w,e,r in rows if (v,w)==('v2',8) and e in routes[claim]]
    result={(False,False):'not-demonstrated',(False,True):'failed',
            (True,False):'covered',(True,True):'conflicting'}
    return result[(selected.count('pass')>0,selected.count('fail')>0)],len(selected)

def check(claim,rows,want=None):
    p,q=primary(claim,rows),second(claim,rows)
    if p!=q or (want is not None and p!=want):
        raise RuntimeError((claim,rows,p,q,want))
    return p

def main():
    S=('v2',8,'stub','pass')
    M=('v2',8,'sim','pass')
    F=('v2',8,'sim','fail')
    O=('v1',8,'sim','fail')
    W=('v2',7,'sim','pass')
    N=('v2',8,'board','not-run')
    cases=[
        ('order',(),('not-demonstrated',0)),
        ('order',(S,),('covered',1)),
        ('ticks',(S,),('not-demonstrated',0)),
        ('ticks',(S,M),('covered',1)),
        ('physical',(M,N),('not-demonstrated',1)),
        ('ticks',(M,F),('conflicting',2)),
        ('ticks',(F,O),('failed',1)),
        ('ticks',(W,O),('not-demonstrated',0)),
    ]
    for i,(c,rows,want) in enumerate(cases,1):
        print(i,*check(c,rows,want))
    count=0
    for n in range(6):
        for rows in product((S,M,F,O,W,N),repeat=n):
            for c in ('order','ticks','physical'):
                a=check(c,rows)
                check(c,rows[::-1]+(('v3',8,'board','pass'),),a)
                count+=1
    print('grid',count,'with reversed rows and synthetic irrelevant evidence')
if __name__=='__main__':
    main()
