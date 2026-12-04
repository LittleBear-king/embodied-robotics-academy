"""Paper-only eligibility of synthetic records; no network/clock/device operations."""
from itertools import product

# At each virtual tick, either no arrival or one (epoch, sequence, issued_tick).
def play(rows):
    last=None
    deadline=None
    audit=[]
    for t,row in enumerate(rows):
        reason='NONE'
        if row is not None:
            epoch,seq,issued=row
            if epoch!='A':
                reason='EPOCH'
            elif not (0<=t-issued<2):
                reason='AGE'
            elif last is not None and seq<=last:
                reason='ORDER'
            else:
                last,deadline=seq,t+3
                reason='ACCEPTED'
        audit.append((reason,'LIVE' if deadline is not None and t<deadline else 'EXPIRED',deadline))
    return tuple(audit)

def eq(a,b):
    if a!=b:
        raise RuntimeError((a,b))

eq(play([None,('A',2,0),('A',2,2),None,('B',8,4),None]),(
    ('NONE','EXPIRED',None),('ACCEPTED','LIVE',4),('ORDER','LIVE',4),
    ('NONE','LIVE',4),('EPOCH','EXPIRED',4),('NONE','EXPIRED',4)))
eq(play([('A',1,0),None,('A',2,0),('A',2,3),None,None,None]),(
    ('ACCEPTED','LIVE',3),('NONE','LIVE',3),('AGE','LIVE',3),
    ('ACCEPTED','LIVE',6),('NONE','LIVE',6),('NONE','LIVE',6),('NONE','EXPIRED',6)))
eq(play([('A',3,0),('A',2,1),('A',4,5),None]),(
    ('ACCEPTED','LIVE',3),('ORDER','LIVE',3),('AGE','LIVE',3),('NONE','EXPIRED',3)))
eq(play([('A',1,0),None,None,None,('A',1,4)]),(
    ('ACCEPTED','LIVE',3),('NONE','LIVE',3),('NONE','LIVE',3),
    ('NONE','EXPIRED',3),('ORDER','EXPIRED',3)))

# Independent prefix oracle: maximum earlier eligible sequence decides whether
# each source row sets a new record; independently mark covered half-open slots.
def oracle(rows):
    possible=[]
    verdict=[]
    booked=[]
    for t,row in enumerate(rows):
        if row is None:
            verdict.append('NONE')
            continue
        ep,i,start=row
        if ep!='A':
            verdict.append('EPOCH')
        elif start not in {t,t-1}:
            verdict.append('AGE')
        else:
            won=not possible or i>max(possible)
            possible.append(i)
            verdict.append('ACCEPTED' if won else 'ORDER')
            if won:
                booked.append(t)
    alive=set().union(*(set(range(t,t+3)) for t in booked))
    return tuple((reason,'LIVE' if t in alive else 'EXPIRED',
                  max((j+3 for j in booked if j<=t),default=None))
                 for t,reason in enumerate(verdict))

count=0
for choice in product(range(6),repeat=6):
    rows=[(None,('A',1,t),('A',2,t-1),('A',3,t-2),
           ('B',5,t),('A',4,t+1))[k] for t,k in enumerate(choice)]
    eq(play(rows),oracle(rows))
    count+=1
print(f'MC079: 4 fixed histories, {count} exact prefix contrasts passed')
