from collections import namedtuple
from itertools import product


Row = namedtuple('Row','event work unit rev fixture route reply domain t0 t1 wall open actor kind parent passed')
BASE = Row('fA','W2','A','R2','J2',('bind','test','review'),
           ('A','fA'),('M3','M3'),2,6,(100,97),True,'reviewer','first',None,False)
RETEST = BASE._replace(event='rA',reply=('A','rA'),kind='retest',parent='fA',passed=True)
OTHER = BASE._replace(event='fB',unit='B',reply=('B','fB'),passed=True)


def reason(row, accepted, first):
    if (row.work,row.unit,row.rev) not in (('W2','A','R2'),('W2','B','R2')):
        return 'ORDER'
    if row.fixture!='J2':
        return 'FIXTURE'
    if row.route!=('bind','test','review'):
        return 'ROUTE'
    if row.reply!=(row.unit,row.event):
        return 'REPLY'
    if row.domain!=('M3','M3') or not 0<=row.t1-row.t0<=4:
        return 'CLOCK'
    if not row.open:
        return 'ISOLATED'
    if row.actor!='reviewer':
        return 'DENY'
    if row.kind=='first' and row.parent is None and row.unit not in first:
        return 'FIRST'
    if (row.kind=='retest' and first.get(row.unit)==row.parent and
            row.parent is not None and row.parent in accepted):
        return 'RETEST'
    return 'RELATION'


def replay(batches):
    seen, accepted, first, audit = {}, {}, {}, []
    for batch in batches:
        for row in batch:
            if row.event in seen:
                audit.append('REPEAT' if seen[row.event]==row else 'CONFLICT')
                continue
            seen[row.event]=row
            label=reason(row,accepted,first)
            if label in ('FIRST','RETEST'):
                accepted[row.event]=row
                if label=='FIRST':
                    first[row.unit]=row.event
            audit.append(label)
    return tuple(accepted),sum(accepted[k].passed for k in first.values()),len(first),tuple(audit)


def check(a,b):
    if a!=b:
        raise RuntimeError((a,b))


def main():
    packet=(BASE,RETEST,OTHER)
    check(replay([packet]),(('fA','rA','fB'),1,2,('FIRST','RETEST','FIRST')))
    check(replay([packet,packet]),(('fA','rA','fB'),1,2,('FIRST','RETEST','FIRST','REPEAT','REPEAT','REPEAT')))
    check(replay([(BASE,), (BASE._replace(passed=True),)]),(('fA',),0,1,('FIRST','CONFLICT')))
    check(replay([(RETEST,BASE),(RETEST,)]),(('fA',),0,1,('RELATION','FIRST','REPEAT')))
    check(replay([(BASE._replace(wall=(1,300)),)])[:3],(('fA',),0,1))
    count=0
    choices = [
        ('work','W9'),('fixture','J1'),('route',('bind','review')),
        ('reply',('B','fA')),('domain',('M3','M4')),('open',False),('actor','guest')
    ]
    labels=('ORDER','FIXTURE','ROUTE','REPLY','CLOCK','ISOLATED','DENY')
    for mask in product((False,True),repeat=len(choices)):
        modified=BASE._replace(**{key:value for (key,value),on in zip(choices,mask) if on})
        once=replay([(modified,)])
        twice=replay([(modified,),(modified,)])
        first_bad=next((i for i,on in enumerate(mask) if on),None)
        if first_bad is None:
            check(once,(('fA',),0,1,('FIRST',)))
        else:
            check(once,((),0,0,(labels[first_bad],)))
        check(twice,(*once[:3],(*once[3],'REPEAT')))
        count+=1
    print(f'PASS fixed=5 independent={count} synthetic_only no_execution')


if __name__=='__main__':
    main()
