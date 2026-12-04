from itertools import product

TOKENS=('ordinary','ordinary-closed','emergency','evidence','signed-report','silence')

def machine(events):
    ordinary=False
    emergency='no-paper-alert'
    reports=[]
    for x in events:
        if x=='ordinary':
            ordinary=True
        elif x=='ordinary-closed':
            ordinary=False
        elif x=='emergency':
            emergency='paper-alert'
        elif x=='evidence' and emergency=='paper-alert':
            emergency='ready-for-report-review'
        elif x=='signed-report' and emergency=='ready-for-report-review':
            emergency='paper-report-closed'
        reports.append((ordinary,emergency,False))
    return tuple(reports)

def independent(events):
    result=[]
    for i in range(len(events)):
        r=events[:i+1]
        marks=[k for k,t in enumerate(r) if t in ('ordinary','ordinary-closed')]
        ordinary=bool(marks and r[marks[-1]]=='ordinary')
        last=max((k for k,t in enumerate(r) if t=='emergency'),default=-1)
        if last==-1:
            label='no-paper-alert'
        else:
            after=r[last+1:]
            if 'evidence' not in after:
                label='paper-alert'
            elif 'signed-report' not in after[after.index('evidence')+1:]:
                label='ready-for-report-review'
            else:
                label='paper-report-closed'
        result.append((ordinary,label,False))
    return tuple(result)

def check(rows,want=None):
    a,b=machine(rows),independent(rows)
    if a!=b or (want is not None and a!=want):
        raise RuntimeError((rows,a,b,want))
    return a

def main():
    N,A,W,C='no-paper-alert','paper-alert','ready-for-report-review','paper-report-closed'
    cases=[
        ((),()),
        (('ordinary','ordinary-closed'),((True,N,False),(False,N,False))),
        (('emergency','silence','ordinary-closed'),((False,A,False),)*3),
        (('emergency','signed-report','evidence'),((False,A,False),(False,A,False),(False,W,False))),
        (('ordinary','emergency','evidence','signed-report'),
         ((True,N,False),(True,A,False),(True,W,False),(True,C,False))),
        (('emergency','evidence','emergency','signed-report'),((False,A,False),(False,W,False),(False,A,False),(False,A,False))),
        (('evidence','signed-report','emergency'),((False,N,False),(False,N,False),(False,A,False))),
        (('emergency','evidence','signed-report','silence'),((False,A,False),(False,W,False),(False,C,False),(False,C,False))),
    ]
    for i,(rows,want) in enumerate(cases,1):
        print(i,*check(rows,want))
    count=0
    for n in range(7):
        for rows in product(TOKENS,repeat=n):
            a=check(rows)
            masked=tuple(x for x in rows if x not in ('ordinary','ordinary-closed'))
            reference=[v[1] for v in check(masked)]
            if [v[1] for x,v in zip(rows,a) if x not in ('ordinary','ordinary-closed')]!=reference:
                raise RuntimeError(('ordinary coupled into emergency ledger',rows))
            if any(v[2] for v in a):
                raise RuntimeError(('external action',rows))
            count+=1
    print('grid',count,'paper reports only; no motion state')
if __name__=='__main__':
    main()
