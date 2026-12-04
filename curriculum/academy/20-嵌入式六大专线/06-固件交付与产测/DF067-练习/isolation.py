from itertools import product


KEY1 = ('paper-A', 1)
KEY2 = ('paper-B', 2)


def replay(events):
    key = None
    gate = False
    candidate = None
    sealed = {}
    retired = set()
    audit = []
    for op, target, value in events:
        if op == 'open':
            if key is not None or target in retired:
                audit.append('REJECT_OPEN')
                continue
            key, gate = target, True
            audit.append('OPEN')
        elif target != key or key is None:
            audit.append('FOREIGN')
        elif op == 'detach':
            retired.add(key)
            key, gate, candidate = None, False, None
            audit.append('ISOLATED')
        elif op == 'result':
            if candidate is None:
                candidate = value
                audit.append('STAGED')
            elif candidate == value:
                audit.append('REPEAT')
            else:
                audit.append('CONFLICT')
                retired.add(key)
                key, gate, candidate = None, False, None
        elif op == 'seal' and candidate is not None:
            sealed[key] = candidate
            retired.add(key)
            key, gate, candidate = None, False, None
            audit.append('SEALED')
        else:
            audit.append('REJECT')
    return key,gate,candidate,sealed,tuple(audit)


def verify(actual,expected):
    if actual != expected:
        raise RuntimeError((actual,expected))


def main():
    start = ('open',KEY1,None)
    result = ('result',KEY1,4)
    disconnect = ('detach',KEY1,None)
    seal = ('seal',KEY1,None)
    start2 = ('open',KEY2,None)
    verify(replay([start,result,disconnect,seal]), (None,False,None,{},('OPEN','STAGED','ISOLATED','FOREIGN')))
    verify(replay([start,result,seal,disconnect]), (None,False,None,{KEY1:4},('OPEN','STAGED','SEALED','FOREIGN')))
    verify(replay([start,disconnect,start2,result]), (KEY2,True,None,{},('OPEN','ISOLATED','OPEN','FOREIGN')))
    verify(replay([start,disconnect,start]), (None,False,None,{},('OPEN','ISOLATED','REJECT_OPEN')))
    verify(replay([start,seal]), (KEY1,True,None,{},('OPEN','REJECT')))
    verify(replay([start,result,result]), (KEY1,True,4,{},('OPEN','STAGED','REPEAT')))
    verify(replay([start,result,('result',KEY1,7),seal]), (None,False,None,{},('OPEN','STAGED','CONFLICT','FOREIGN')))
    verify(replay([start,('detach',KEY2,None),result,seal]), (None,False,None,{KEY1:4},('OPEN','FOREIGN','STAGED','SEALED')))
    total = 0
    for tail in product((result,disconnect,seal,('result',KEY2,7)),repeat=5):
        current,gate,candidate,stored,_ = replay([start,*tail])
        closing = next(((i,row) for i,row in enumerate(tail)
                        if row==disconnect or (row==seal and result in tail[:i])), None)
        if closing is None:
            expected = (KEY1,True,4 if result in tail else None,{})
        else:
            expected = (None,False,None,{KEY1:4} if closing[1]==seal else {})
        verify((current,gate,candidate,stored),expected)
        total += 1
    print(f'PASS fixed=8 independent={total} synthetic_only no_hardware')


if __name__ == '__main__':
    main()
