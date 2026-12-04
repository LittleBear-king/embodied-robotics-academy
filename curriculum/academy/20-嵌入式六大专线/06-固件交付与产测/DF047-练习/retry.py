from itertools import product

def replay(events):
    mount, local, total, ignored = 0, 0, 0, 0
    outcome='OPEN'
    for action, generation in events:
        if outcome!='OPEN' or generation!=mount:
            ignored+=1
        elif action=='SWAP':
            if mount==1 or total==3:
                outcome='BLOCKED'
            else:
                mount, local = mount+1, 0
        elif action in ('PASS','FAIL'):
            if local==2 or total==3:
                outcome='BLOCKED'
            else:
                total+=1
                local+=1
                if action=='PASS':
                    outcome='PAPER_PASS'
        else:
            raise ValueError(action)
    return outcome,mount,local,total,ignored

def check(got,want):
    if got!=want:
        raise RuntimeError(f'{got!r} != {want!r}')

def main():
    f=('FAIL',0)
    s=('SWAP',0)
    p=('PASS',1)
    cases=(
        ((f,f),('OPEN',0,2,2,0)),
        ((f,f,f),('BLOCKED',0,2,2,0)),
        ((f,f,s,p),('PAPER_PASS',1,1,3,0)),
        ((f,f,s,('FAIL',1),p),('BLOCKED',1,1,3,0)),
        ((f,s,('PASS',0),p),('PAPER_PASS',1,1,2,1)),
        ((s,('SWAP',1),p),('BLOCKED',1,0,0,1)),
        ((('PASS',0),s,p),('PAPER_PASS',0,1,1,2)),
    )
    for data,want in cases:
        check(replay(data),want)
    count=0
    for before,after,swap,last,stale in product(range(5),range(5),range(2),range(2),range(2)):
        rows=(f,)*before
        if swap:
            rows+=(s,)
        rows+=(('FAIL',swap),)*after
        if stale:
            rows+=(('PASS',9),)
        if last:
            rows+=(('PASS',swap),)
        if before>2:
            want=('BLOCKED',0,2,2,len(rows)-3)
        else:
            used_before=before if swap else 0
            requests=after+last if swap else before+after+last
            maximum=min(2,3-used_before)
            used=min(requests,maximum)
            good=last and requests<=maximum
            failed=requests>maximum
            ignored=stale+max(0,requests-maximum-1)
            want=('BLOCKED' if failed else 'PAPER_PASS' if good else 'OPEN',swap,used,used_before+used,ignored)
        check(replay(rows),want)
        count+=1
    print(f'PASS fixed={len(cases)} independent={count} synthetic_only')

if __name__=='__main__':
    main()
