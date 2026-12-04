from itertools import product

def status(kind, active, clean, ticket):
    epoch, requester, reviewer, confirmed = ticket
    authorized = epoch == 4 and requester == 'maint' and reviewer == 'review' and confirmed
    if active is not False:
        return ('active' if active else 'unknown'), False
    if clean < 2:
        return 'waiting-evidence', False
    if kind == 'transient':
        return 'closed-in-ledger', False
    if not authorized:
        return 'latched', False
    return 'manual-close-eligible', False

def model(kind, active, clean, ticket):
    stage = {True:'active', None:'unknown', False:'inactive'}[active]
    eligible_tickets = {(4,'maint','review',True)}
    stages = {
        (False,False):'latched',
        (False,True):'manual-close-eligible',
        (True,False):'closed-in-ledger',
        (True,True):'closed-in-ledger',
    }
    if stage == 'inactive':
        stage = ('waiting-evidence' if clean in (0,1) else
                 stages[kind == 'transient', ticket in eligible_tickets])
    return stage, False

def check(kind, active, clean, ticket, expected=None):
    a, b = status(kind,active,clean,ticket), model(kind,active,clean,ticket)
    if a != b or a[1] is not False or (expected is not None and a[0] != expected):
        raise RuntimeError((kind,active,clean,ticket,a,b,expected))
    return a

def report():
    signed = (4,'maint','review',True)
    old = (3,'maint','review',True)
    ack = (4,'maint','review',False)
    wrong = (4,'review','maint',True)
    cases = [
        ('latched',True,2,signed,'active'),
        ('latched',None,2,signed,'unknown'),
        ('latched',False,1,signed,'waiting-evidence'),
        ('latched',False,2,old,'latched'),
        ('latched',False,2,ack,'latched'),
        ('latched',False,2,wrong,'latched'),
        ('latched',False,2,signed,'manual-close-eligible'),
        ('transient',False,2,wrong,'closed-in-ledger'),
        ('transient',None,3,wrong,'unknown'),
        ('transient',True,3,signed,'active'),
        ('transient',False,0,signed,'waiting-evidence'),
    ]
    for i, (kind, active, clean, ticket, want) in enumerate(cases,1):
        print(i,*check(kind,active,clean,ticket,want))
    count = 0
    tickets = list(product((3,4,5),('maint','review','other'),
                           ('maint','review','other'),(False,True)))
    for kind,active,clean,ticket in product(('latched','transient'),
                                           (True,None,False),range(4),tickets):
        check(kind,active,clean,ticket)
        count += 1
    print('exhaustive',count,'motion-output-never-modeled')
if __name__ == '__main__':
    report()
