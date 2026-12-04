from itertools import product


FIRST=('f','unit-A','first',None,False)
RETRY=('r','unit-A','retest','f',True)
ALT=('r','unit-A','retest','f',False)


def replay(rows):
    records={}
    first={}
    audit=[]
    for row in rows:
        key,unit,kind,parent,passed=row
        if key in records:
            audit.append('DUPLICATE' if records[key]==row else 'CONFLICT')
        elif kind=='first' and parent is None and unit not in first:
            records[key]=row
            first[unit]=key
            audit.append('FIRST')
        elif kind=='retest' and first.get(unit)==parent and parent is not None:
            records[key]=row
            audit.append('RETEST')
        else:
            audit.append('REJECT')
    return tuple(records.values()),sum(records[k][-1] for k in first.values()),len(first),tuple(audit)


def check(actual,expected):
    if actual!=expected:
        raise RuntimeError((actual,expected))


def main():
    check(replay([FIRST,RETRY]),((FIRST,RETRY),0,1,('FIRST','RETEST')))
    check(replay([FIRST,RETRY,RETRY]),((FIRST,RETRY),0,1,('FIRST','RETEST','DUPLICATE')))
    check(replay([FIRST,RETRY,ALT]),((FIRST,RETRY),0,1,('FIRST','RETEST','CONFLICT')))
    check(replay([RETRY,FIRST]),((FIRST,),0,1,('REJECT','FIRST')))
    check(replay([FIRST,('g','unit-A','first',None,True)]),((FIRST,),0,1,('FIRST','REJECT')))
    check(replay([FIRST,('r','unit-B','retest','f',True)]),((FIRST,),0,1,('FIRST','REJECT')))
    check(replay([FIRST,('r','unit-A','retest','f',False)]),((FIRST,ALT),0,1,('FIRST','RETEST')))
    check(replay([FIRST,('b','unit-B','first',None,True),RETRY])[1:3],(1,2))
    count=0
    for seq in product((FIRST,RETRY,ALT),repeat=6):
        i=seq.index(FIRST) if FIRST in seq else len(seq)
        after=[r for r in seq[i+1:] if r in (RETRY,ALT)]
        expect=() if i==len(seq) else (FIRST,*after[:1])
        check(replay(seq)[:3],(expect,0,int(i<len(seq))))
        count+=1
    print(f'PASS fixed=8 independent={count} synthetic_only')


if __name__=='__main__':
    main()
