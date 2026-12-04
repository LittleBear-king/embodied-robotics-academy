"""Metadata provenance worksheet. Pure tuples; no frames, imports of I/O, or clocks."""
from collections import Counter
from itertools import product
from typing import NamedTuple

class Row(NamedTuple):
    item: str
    site: str
    owner: str
    generation: int
    result: str
    value: object

TARGET = ('entry', 'Q', 2)
ALLOW = frozenset((0, 2))
TABLE = (
    Row('a','entry','Q',2,'ok',0),
    Row('b','entry','Q',2,'absent',None),
    Row('c','entry','Q',2,'unsupported',None),
    Row('d','exit','Q',2,'ok',0),
    Row('e','entry','Q',1,'ok',0),
    Row('f','entry','Q',2,'ok',1),
    Row('g','entry','R',2,'ok',0),
    Row('h','entry','Q',2,'ok',None),
    Row('i','entry','Q',2,'absent',0),
    Row('j','entry','Q',2,'ok',2),
)

def decide(row):
    if row[1:4] != TARGET:
        return 'OUTSIDE'
    kind, value = row[4:]
    if kind in ('absent', 'unsupported') and value is None:
        return kind.upper()
    if kind != 'ok' or type(value) is not int or value not in range(3):
        return 'INVALID'
    return 'MATCH' if value in ALLOW else 'NONMATCH'

def audit(expected, rows):
    received = {}
    for row in rows:
        if row.item not in expected or row.item in received:
            return 'COVERAGE'
        received[row.item] = decide(row)
    if set(received) != set(expected):
        return 'COVERAGE'
    return dict(Counter(received.values()))

# Second rule as finite relation of accepted tuples (including value type).
INT = int
NIL = type(None)
REL = {
    ('ok', INT, 0):'MATCH', ('ok', INT, 1):'NONMATCH',
    ('ok', INT, 2):'MATCH', ('unsupported', NIL, None):'UNSUPPORTED',
    ('absent', NIL, None):'ABSENT',
}

def check(label, a, b):
    if a != b:
        raise SystemExit(f'{label}: {a!r} != {b!r}')

def main():
    expected = tuple(x.item for x in TABLE)
    base = {'MATCH':2,'NONMATCH':1,'ABSENT':1,'UNSUPPORTED':1,'OUTSIDE':3,'INVALID':2}
    same_value = next(x for x in TABLE if x.item == 'a')
    tests = [
        ('baseline', audit(expected,TABLE), base),
        ('reverse', audit(expected,TABLE[::-1]), base),
        ('delete', audit(expected,TABLE[1:]), 'COVERAGE'),
        ('duplicate', audit(expected,TABLE + TABLE[:1]), 'COVERAGE'),
        ('unplanned', audit(expected,TABLE + (same_value._replace(item='z'),)), 'COVERAGE'),
        ('zero entry', decide(same_value), 'MATCH'),
        ('zero exit', decide(same_value._replace(site='exit')), 'OUTSIDE'),
        ('zero absent', decide(same_value._replace(result='absent')), 'INVALID'),
        ('bool not int', decide(same_value._replace(value=False)), 'INVALID'),
        ('unknown status', decide(same_value._replace(result='mystery',value=None)), 'INVALID'),
    ]
    for c in tests:
        check(*c)
    grid = 0
    for s,o,g,r,v in product(('entry','exit','other'),('Q','R','?'),(0,1,2,3),
           ('ok','absent','unsupported','mystery'),(None,-1,0,1,2,3,False,'')):
        row = Row('x',s,o,g,r,v)
        wanted = REL.get((r,type(v),v),'INVALID') if (s,o,g)==TARGET else 'OUTSIDE'
        check(row, decide(row), wanted)
        grid += 1
    print('LN041 synthetic hook and metadata')
    print(f'fixed={len(tests)} relation_grid={grid}')
    print('planned=10 scoped=7 match=2 nonmatch=1 absent=1 unsupported=1 invalid=2 outside=3')
    print('entry zero=MATCH exit zero=OUTSIDE absent plus zero=INVALID; absent row=COVERAGE')

if __name__ == '__main__':
    main()
