import hashlib
from itertools import product

def content(values):
    return ('\n'.join(str(n) for n in values)+'\n').encode('ascii')

def stamp(data):
    return hashlib.sha256(data).hexdigest()

def decide(data, digest, source, capture, seal, judgment):
    if (data is None or digest is None):
        return 'NO_RAW'
    if source!='FIRST' or not capture<seal<judgment:
        return 'UNBOUND'
    if stamp(data)!=digest:
        return 'MISMATCH'
    try:
        values=tuple(map(int,data.decode('ascii').splitlines()))
    except (UnicodeError,ValueError):
        return 'INCOMPLETE'
    if len(values)!=3 or data!=content(values):
        return 'INCOMPLETE'
    return 'PAPER_ACCEPT' if all(v<=4 for v in values) else 'PAPER_REJECT'

def check(got,want):
    if got!=want:
        raise RuntimeError(f'{got!r} != {want!r}')

def main():
    good=content((1,4,3))
    bad=content((1,5,3))
    short=content((1,3))
    cases=(
        ((good,stamp(good),'FIRST',1,2,3),'PAPER_ACCEPT'),
        ((bad,stamp(bad),'FIRST',1,2,3),'PAPER_REJECT'),
        ((bad,stamp(good),'FIRST',1,2,3),'MISMATCH'),
        ((short,stamp(short),'FIRST',1,2,3),'INCOMPLETE'),
        ((good,stamp(good),'RETEST',1,2,3),'UNBOUND'),
        ((good,stamp(good),'FIRST',1,3,2),'UNBOUND'),
        ((good,stamp(good),'FIRST',1,2,2),'UNBOUND'),
        ((None,stamp(good),'FIRST',1,2,3),'NO_RAW'),
    )
    for a,w in cases:
        check(decide(*a),w)
    n=0
    for data_no,known,first,ordered,match in product(range(4),*(range(2),)*4):
        raw=(None,short,good,bad)[data_no]
        digest=None if not known else stamp(raw or good) if match else 'different'
        miss=(data_no==0 or not known, not (first and ordered),not match,data_no==1,data_no==2,True)
        want=('NO_RAW','UNBOUND','MISMATCH','INCOMPLETE','PAPER_ACCEPT','PAPER_REJECT')[miss.index(True)]
        check(decide(raw,digest,('RETEST','FIRST')[first],0,1,1+ordered),want)
        n+=1
    print(f'PASS fixed={len(cases)} independent={n} synthetic_only')

if __name__=='__main__':
    main()
