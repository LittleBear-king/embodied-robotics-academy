"""A mode-policy worksheet, no network types or actual activity."""
from collections import Counter
from itertools import product
from typing import NamedTuple

class Ticket(NamedTuple):
    key: str
    requested: str
    effective: str
    proof: bool
    field: str
    policy: str

MODES = ('generic', 'native', 'offload')
FIELDS = ('valid', 'absent', 'unsupported', 'conflict')
PLAN = (
    Ticket('a','native','native',True,'valid','strict'),
    Ticket('b','native','generic',True,'valid','strict'),
    Ticket('c','native','generic',True,'valid','portable'),
    Ticket('d','native','generic',True,'absent','portable'),
    Ticket('e','native','native',True,'unsupported','portable'),
    Ticket('f','offload','offload',False,'valid','strict'),
    Ticket('g','native','native',True,'conflict','strict'),
    Ticket('h','offload','offload',True,'valid','portable'),
    Ticket('i','generic','generic',True,'valid','strict'),
    Ticket('j','generic','generic',True,'absent','strict'),
)

def evaluate(t):
    if t.requested not in MODES or t.policy not in ('strict','portable'):
        return 'INVALID'
    if not t.proof or t.effective not in MODES:
        return 'UNPROVEN'
    if t.requested != t.effective and not (
            t.policy == 'portable' and (t.requested,t.effective)==('native','generic')):
        return 'MODE_MISMATCH'
    if t.field not in FIELDS or t.field == 'conflict':
        return 'INVALID'
    if t.field == 'unsupported':
        return 'UNSUPPORTED'
    if t.field == 'absent':
        return 'ABSENT'
    return 'EXACT' if t.requested == t.effective else 'FALLBACK'

def audit(expected, rows):
    names = tuple(t.key for t in rows)
    if Counter(names) != Counter(expected) or len(names) != len(set(names)):
        return 'COVERAGE'
    return dict(Counter(evaluate(t) for t in rows))

def reference():
    table = {}
    def insert(requests, actuals, proofs, fields, policies, result, pair=None):
        for r,a,p,f,s in product(requests,actuals,proofs,fields,policies):
            if pair is None or (r,a) in pair:
                table.setdefault((r,a,p,f,s),result)
    m = MODES + ('?',)
    fs = FIELDS + ('?',)
    ps = ('strict','portable','?')
    q = (False,True)
    insert(('?',),m,q,fs,ps,'INVALID')
    insert(m,m,q,fs,('?',),'INVALID')
    insert(m,m,(False,),fs,ps,'UNPROVEN')
    insert(m,('?',),q,fs,ps,'UNPROVEN')
    mismatch = {(r,a) for r,a in product(MODES,repeat=2) if r!=a}
    fallback = {('native','generic')}
    insert(m,m,q,fs,('strict',),'MODE_MISMATCH',mismatch)
    insert(m,m,q,fs,('portable',),'MODE_MISMATCH',mismatch-fallback)
    for fields,outcome in [(('conflict','?'),'INVALID'),(('absent',),'ABSENT'),
                           (('unsupported',),'UNSUPPORTED')]:
        insert(m,m,q,fields,ps,outcome)
    insert(m,m,q,('valid',),ps,'EXACT',{(k,k) for k in MODES})
    insert(m,m,q,('valid',),('portable',),'FALLBACK',fallback)
    return table

def check(label, value, expected):
    if value != expected:
        raise SystemExit(f'{label}: {value!r} != {expected!r}')

def main():
    expected = tuple(t.key for t in PLAN)
    counts = dict(EXACT=3,FALLBACK=1,ABSENT=2,UNSUPPORTED=1,
                  MODE_MISMATCH=1,UNPROVEN=1,INVALID=1)
    fixed = [
        ('plan', audit(expected,PLAN), counts),
        ('reversed', audit(expected,PLAN[::-1]), counts),
        ('missing', audit(expected,PLAN[1:]), 'COVERAGE'),
        ('repeat', audit(expected,PLAN[:-1]+PLAN[:1]), 'COVERAGE'),
        ('mode a', evaluate(PLAN[1]), 'MODE_MISMATCH'),
        ('mode b', evaluate(PLAN[2]), 'FALLBACK'),
        ('mode c', evaluate(PLAN[3]), 'ABSENT'),
        ('native not guaranteed', evaluate(PLAN[4]), 'UNSUPPORTED'),
        ('offload request only', evaluate(PLAN[5]), 'UNPROVEN'),
        ('field conflict', evaluate(PLAN[6]), 'INVALID'),
    ]
    for case in fixed:
        check(*case)
    tab = reference()
    n = 0
    for v in product(MODES+('?',),MODES+('?',),(False,True),FIELDS+('?',),
                     ('strict','portable','?')):
        check(v,evaluate(Ticket('x',*v)),tab[v])
        n += 1
    print('LN042 synthetic execution-mode ledger')
    print(f'fixed={len(fixed)} relation_grid={n}')
    print('planned=10 exact=3 fallback=1 mismatch=1 unproven=1 absent=2 unsupported=1 invalid=1')
    print('same generic evidence: strict mismatch vs portable fallback; missing field remains absent')

if __name__ == '__main__':
    main()
