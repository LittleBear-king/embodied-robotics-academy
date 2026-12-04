from itertools import product

MASK = 0x03
def audit(boot, slot, log):
    if slot is None:
        result = ('no-snapshot', None, False)
    else:
        epoch, phase, committed, integrity, raw = slot
        if epoch != boot:
            result = ('wrong-boot', None, False)
        elif not committed or not integrity or phase != 'before-clear':
            result = ('unqualified', None, False)
        else:
            result = ('observed', bool(raw & 1), bool(raw & ~MASK))
    return (*result, 'absent' if log is None else
            'same-boot' if log == boot else 'prior-or-other')

def independent(boot, slot, log):
    logs = ('absent', 'same-boot', 'prior-or-other')
    lclass = logs[0 if log is None else 1 if boot == log else 2]
    if slot is None:
        return 'no-snapshot', None, False, lclass
    b, p, c, i, r = slot
    table = {
        (False, False): 'wrong-boot',
        (False, True): 'wrong-boot',
        (True, False): 'unqualified',
        (True, True): 'observed',
    }
    key = b == boot, (p, c, i) == ('before-clear', True, True)
    state = table[key]
    shown = r in (1,3,5,7) if key == (True,True) else None
    extra = key == (True,True) and r in (4,5,6,7)
    return state, shown, extra, lclass

def check(boot, slot, log, wanted=None):
    a, b = audit(boot, slot, log), independent(boot, slot, log)
    if a != b or (wanted is not None and a != wanted):
        raise RuntimeError((boot,slot,log,a,b,wanted))
    return a

def report():
    cases = [
        (None, None, ('no-snapshot',None,False,'absent')),
        ((4,'before-clear',True,True,1),None,('observed',True,False,'absent')),
        ((4,'before-clear',True,True,3),3,('observed',True,False,'prior-or-other')),
        ((4,'before-clear',True,True,0),4,('observed',False,False,'same-boot')),
        ((4,'after-clear',True,True,0),4,('unqualified',None,False,'same-boot')),
        ((3,'before-clear',True,True,1),4,('wrong-boot',None,False,'same-boot')),
        ((4,'before-clear',False,True,1),None,('unqualified',None,False,'absent')),
        ((4,'before-clear',True,False,1),3,('unqualified',None,False,'prior-or-other')),
        ((4,'before-clear',True,True,5),5,('observed',True,True,'prior-or-other')),
        ((4,'before-clear',True,True,4),None,('observed',False,True,'absent')),
    ]
    for k,(slot,log,wanted) in enumerate(cases,1):
        print(k,*check(4,slot,log,wanted))
    counts = 0
    pool = [None]+list(product((3,4,5),('before-clear','after-clear'),
                              (False,True),(False,True),range(8)))
    for b,slot,log in product((3,4,5),pool,(None,3,4,5)):
        res = check(b,slot,log)
        check(b,slot,None,(*res[:3],'absent'))
        counts += 1
    print('exhaustive', counts, 'plus absent-log invariance')

if __name__ == '__main__':
    report()
