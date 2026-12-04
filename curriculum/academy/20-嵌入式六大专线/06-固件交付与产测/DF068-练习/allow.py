from itertools import product

RULES = {
    ('operator','paper-1','preview','sample-A'):'READY',
    ('reviewer','paper-1','read-note','sample-A'):'SEALED',
    ('reviewer','paper-2','read-note','sample-B'):'SEALED',
}


def decide(binding, phase, version):
    if binding is None or phase is None or version is None:
        return 'MISSING'
    if version != 'V1':
        return 'WRONG_RULE'
    if binding not in RULES:
        return 'DENY'
    if phase != RULES[binding]:
        return 'WRONG_PHASE'
    return 'MODEL_ALLOWED'


def eq(a,b):
    if a!=b:
        raise RuntimeError((a,b))


def main():
    good = ('operator','paper-1','preview','sample-A')
    eq(decide(good,'READY','V1'),'MODEL_ALLOWED')
    eq(decide(good,'SEALED','V1'),'WRONG_PHASE')
    eq(decide(good,'READY','V2'),'WRONG_RULE')
    eq(decide(None,'READY','V1'),'MISSING')
    eq(decide(good,None,'V1'),'MISSING')
    eq(decide(('reviewer',*good[1:]),'READY','V1'),'DENY')
    eq(decide((good[0],'paper-2',*good[2:]),'READY','V1'),'DENY')
    eq(decide((*good[:2],'read-note',good[-1]),'READY','V1'),'DENY')
    eq(decide((*good[:3],'sample-B'),'READY','V1'),'DENY')
    expected = {
      ('operator','paper-1','preview','sample-A','READY','V1'),
      ('reviewer','paper-1','read-note','sample-A','SEALED','V1'),
      ('reviewer','paper-2','read-note','sample-B','SEALED','V1'),
    }
    count=0
    for row in product(('operator','reviewer','other'),('paper-1','paper-2','paper-9'),
                       ('preview','read-note','other'),('sample-A','sample-B','sample-C'),
                       ('READY','SEALED','STOP'),('V1','V2')):
        eq(decide(row[:4],row[4],row[5])=='MODEL_ALLOWED',row in expected)
        count+=1
    print(f'PASS fixed=9 independent={count} synthetic_only no_execution')


if __name__=='__main__':
    main()
