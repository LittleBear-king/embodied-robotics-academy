from itertools import product

def replay(value, policy):
    return value <= {'V1':4,'V2':5}[policy]

def review(a,b):
    if a[0]!='S1' or b[0]!='S2' or any(r[3] not in ('V1','V2') for r in (a,b)):
        return 'INVALID'
    if a[1:3]!=b[1:3] or a[4]!=b[4]:
        return 'UNMATCHED'
    if a[5]!=b[5]:
        return 'INPUT_DIFFERS'
    value=a[5]
    if any(r[6]!=replay(value,r[3]) for r in (a,b)):
        return 'REPORT_MISMATCH'
    return 'RULE_EXPLAINS' if a[6]!=b[6] else 'SAME_DECISION'

def check(got,want):
    if got!=want:
        raise RuntimeError(f'{got!r} != {want!r}')

def main():
    a=('S1','P7','OBS2','V1','U0',5,False)
    b=('S2','P7','OBS2','V2','U0',5,True)
    fixtures=(
        (a,b,'RULE_EXPLAINS'),
        (a,('S2','P8',*b[2:]),'UNMATCHED'),
        (a,(*b[:2],'OBS1',*b[3:]),'UNMATCHED'),
        (a,(*b[:4],'U1',*b[5:]),'UNMATCHED'),
        (a,(*b[:5],4,True),'INPUT_DIFFERS'),
        (a,(*b[:6],False),'REPORT_MISMATCH'),
        (a,(*b[:3],'V0',*b[4:]),'INVALID'),
        ((*a[:5],4,True),(*b[:5],4,True),'SAME_DECISION'),
    )
    for x,y,w in fixtures:
        check(review(x,y),w)
    n=0
    passes=((True,True),(False,True),(False,False))
    for x,y,ga,gb,xa,xb,ua,ub in product(range(3),range(3),range(2),range(2),range(2),range(2),range(2),range(2)):
        a=('S1','P7','OBS2',('V1','V2')[ga],'U0',4+x,bool(xa))
        b=('S2',('P8','P7')[ua],'OBS2',('V1','V2')[gb],('U1','U0')[ub],4+y,bool(xb))
        first=(not (ua and ub),x!=y,(bool(xa),bool(xb))!=(passes[x][ga],passes[y][gb]),xa!=xb,True).index(True)
        check(review(a,b),('UNMATCHED','INPUT_DIFFERS','REPORT_MISMATCH','RULE_EXPLAINS','SAME_DECISION')[first])
        n+=1
    print(f'PASS fixed={len(fixtures)} independent={n} synthetic_only')

if __name__=='__main__':
    main()
