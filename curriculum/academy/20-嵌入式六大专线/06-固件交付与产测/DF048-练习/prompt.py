from itertools import product
def decide(action, view_round, object_ok, evidence, optional):
    if view_round!=2 or not object_ok:
        return ('HOLD','BIND',False)
    if action=='SKIP':
        return ('SKIP_RECORDED','OPTIONAL',False) if optional else ('DENIED','MANDATORY',False)
    if action!='NEXT':
        return ('HOLD','UNKNOWN_INTENT',False)
    if evidence=='NO':
        return ('DENIED','CONTRADICTION',False)
    if evidence!='YES':
        return ('HOLD','MISSING',False)
    return ('PAPER_NEXT','EVIDENCED',True)

def check(got,want):
    if got!=want:
        raise RuntimeError(f'{got!r} != {want!r}')
def main():
    cases=(
        (('NEXT',2,True,'YES',False),('PAPER_NEXT','EVIDENCED',True)),
        (('SKIP',2,True,'YES',False),('DENIED','MANDATORY',False)),
        (('SKIP',2,True,'NO',True),('SKIP_RECORDED','OPTIONAL',False)),
        (('NEXT',1,True,'YES',False),('HOLD','BIND',False)),
        (('SKIP',2,False,'YES',True),('HOLD','BIND',False)),
        (('NEXT',2,True,'UNKNOWN',False),('HOLD','MISSING',False)),
        (('NEXT',2,True,'NO',False),('DENIED','CONTRADICTION',False)),
        (('ESC',2,True,'YES',False),('HOLD','UNKNOWN_INTENT',False)),
    )
    for args,want in cases:
        check(decide(*args),want)
    lookup={
        'NEXT': (('DENIED','CONTRADICTION'),('HOLD','MISSING'),('PAPER_NEXT','EVIDENCED')),
        'MANDATORY': (('DENIED','MANDATORY'),)*3,
        'OPTIONAL': (('SKIP_RECORDED','OPTIONAL'),)*3,
        'ESC': (('HOLD','UNKNOWN_INTENT'),)*3,
    }
    n=0
    for move,matching,ok,index,can_skip in product(('NEXT','SKIP','ESC'),(False,True),(False,True),range(3),(False,True)):
        branch=('OPTIONAL' if can_skip else 'MANDATORY') if move=='SKIP' else move
        msg=lookup[branch][index] if matching and ok else ('HOLD','BIND')
        check(decide(move,1+matching,ok,('NO','UNKNOWN','YES')[index],can_skip),(*msg,msg[0]=='PAPER_NEXT'))
        n+=1
    print(f'PASS fixed={len(cases)} independent={n} synthetic_only')

if __name__=='__main__':
    main()
