from itertools import product

A = ('paper-S1','epoch-3','event-7')
B = ('paper-S1','epoch-4','event-7')
BASE = {A:'ink-four',B:'ink-seven'}


def ingest(committed, key, content):
    if key not in committed:
        committed[key] = content
        return key,content,'STORED'
    if committed[key] == content:
        return key,content,'SAME'
    return key,content,'CONFLICT'


def confirm(pending, receipt):
    key,content,label = receipt
    if key in pending and pending[key] == content and label in ('STORED','SAME'):
        del pending[key]
        return True
    return False


def verify(actual, expected):
    if actual != expected:
        raise RuntimeError((actual,expected))


def main():
    store = {}
    pending = BASE.copy()
    lost = ingest(store,A,BASE[A])
    verify(lost,(A,'ink-four','STORED'))
    verify((store,pending),({A:'ink-four'},BASE))
    second = ingest(store,A,'ink-four')
    verify(second,(A,'ink-four','SAME'))
    verify(confirm(pending,second),True)
    verify(pending,{B:'ink-seven'})
    verify(ingest(store,A,'ink-seven'),(A,'ink-seven','CONFLICT'))
    verify(confirm(pending,(B,'ink-four','STORED')),False)
    verify(confirm(pending,(B,'ink-seven','CONFLICT')),False)
    verify(ingest(store,B,'ink-seven'),(B,'ink-seven','STORED'))
    verify(confirm(pending,lost),False)
    count = 0
    alphabet = tuple(product((A,B),('ink-four','ink-seven'),('drop','lose','ack')))
    for events in product(alphabet,repeat=3):
        target_store = {}
        target_pending = BASE.copy()
        for key,value,transport in events:
            if transport == 'drop':
                continue
            receipt = ingest(target_store,key,value)
            if transport == 'ack':
                confirm(target_pending,receipt)
        delivered = [(k,v,t) for k,v,t in events if t != 'drop']
        first = {k:next(v for j,v,_ in delivered if j==k)
                 for k in BASE if any(j==k for j,_,_ in delivered)}
        remaining = {k:v for k,v in BASE.items()
                     if first.get(k)!=v or (k,v,'ack') not in events}
        verify((target_store,target_pending),(first,remaining))
        count += 1
    print(f'PASS fixed=10 independent={count} synthetic_only')


if __name__=='__main__':
    main()
