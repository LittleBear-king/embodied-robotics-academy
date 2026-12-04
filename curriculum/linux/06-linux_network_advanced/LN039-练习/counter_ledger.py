"""Fixed in-memory teaching records; no system or network telemetry."""
from itertools import product
from math import prod

FIELDS = ('offered', 'admitted', 'reject', 'retry', 'done')
BASE = [
    ('a', 'offer'), ('a', 'admit'), ('b', 'offer'), ('b', 'admit'),
    ('a', 'retry'), ('c', 'offer'), ('c', 'reject'), ('a', 'done'),
    ('b', 'retry'), ('b', 'retry'), ('d', 'offer'), ('d', 'admit'),
]
STEP = {'offer': (None, 'waiting', 'offered'),
        'admit': ('waiting', 'queued', 'admitted'),
        'reject': ('waiting', 'closed', 'reject'),
        'retry': ('queued', 'queued', 'retry'),
        'done': ('queued', 'closed', 'done')}
RECORD = (12, 20, 2, 4, 1, 10, 3)  # fixed resource contract

def tally(rows):
    counts = dict.fromkeys(FIELDS, 0)
    state = {}
    for key, action in rows:
        prev, new, field = STEP[action]
        if state.get(key) != prev:
            raise ValueError((key, action))
        counts[field] += 1
        state[key] = new
    if 'waiting' in state.values():
        raise ValueError('fixture requires resolved intake')
    return tuple(counts.values()), sum(v == 'queued' for v in state.values())

def delta(a, b, width, bound, qualified=True):
    # tuple (identity, epoch, sample number, value); width is source contract
    if not qualified or a is None or b is None:
        return 'UNKNOWN'
    key, generation, t, x = a
    key2, generation2, t2, y = b
    if (key, generation) != (key2, generation2) or t2 <= t:
        return 'UNKNOWN'
    m = 1 << width
    if not (0 <= x < m and 0 <= y < m and bound >= 0):
        return 'INVALID'
    r = (y - x) % m
    if r > bound:
        return 'CONFLICT'
    return 'AMBIGUOUS' if r + m <= bound else r

def resources(workers, slots, count_width, views, exporters, reserve, alignment):
    raw = slots * count_width
    stride = ((raw + alignment - 1) // alignment) * alignment
    # Each copy includes the full worker view; export staging is separate.
    return workers * stride * views + exporters * reserve

def expect(tag, actual, wanted):
    if actual != wanted:
        raise SystemExit(f'{tag}: {actual!r} != {wanted!r}')

def main():
    x = ('solver-A', 1, 2, 14)
    y = ('solver-A', 1, 4, 1)
    fixed = [
        ('ledger', tally(BASE), ((4, 3, 1, 3, 1), 2)),
        ('alternate', tally([(k, a) for k, a in BASE if a != 'retry']),
         ((4, 3, 1, 0, 1), 2)),
        ('wrap', delta(x, y, 4, 5), 3),
        ('too-wide', delta(x, y, 4, 19), 'AMBIGUOUS'),
        ('impossible', delta(x, y, 4, 2), 'CONFLICT'),
        ('epoch', delta(x, ('solver-A', 2, 4, 1), 4, 5), 'UNKNOWN'),
        ('owner', delta(x, ('solver-B', 1, 4, 1), 4, 5), 'UNKNOWN'),
        ('unsupported-zero', delta(('z', 1, 2, 0), ('z', 1, 3, 0), 4, 5, False), 'UNKNOWN'),
        ('supported-zero', delta(('z', 1, 2, 0), ('z', 1, 3, 0), 4, 5), 0),
        ('missing-row', delta(x, None, 4, 5), 'UNKNOWN'),
        ('invalid-width-value', delta(x, ('solver-A', 1, 4, 16), 4, 5), 'INVALID'),
        ('memory', resources(*RECORD), 2026),
        ('zero-alignment-padding', resources(2, 4, 1, 1, 0, 0, 4), 8),
    ]
    for case in fixed:
        expect(*case)
    try:
        tally(BASE + [('a', 'done')])
    except ValueError:
        pass
    else:
        raise SystemExit('second terminal accepted')
    grid = 0
    for w in (1, 2, 3, 4):
        m = 1 << w
        for x0, y0, bnd in product(range(m), range(m), range(2*m+1)):
            choices = [k for k in range(bnd+1) if (x0+k) % m == y0]
            wanted = choices[0] if len(choices) == 1 else ('CONFLICT' if not choices else 'AMBIGUOUS')
            expect('enumeration', delta(('p', 1, 0, x0), ('p', 1, 1, y0), w, bnd), wanted)
            grid += 1
    layouts = 0
    for args in product(range(1, 5), range(1, 6), (1, 2, 3), (1, 2), (0, 1), range(3), (1, 2, 4, 8)):
        w, n, size, views, ex, reserve, align = args
        occupied = []
        for _ in range(prod((w, views))):
            occupied.extend([1] * (n * size))
            while len(occupied) % align:
                occupied.append(0)
        occupied.extend([2] * (ex * reserve))
        expect('layout', resources(*args), len(occupied))
        layouts += 1
    print('LN039 synthetic counter ledger')
    print(f'fixed={len(fixed)+1} modulo_grid={grid} layout_grid={layouts}')
    print('offers=4 admitted=3 reject=1 retry=3 done=1 pending=2')
    print('paired_without_retry: retry=0; unique outcomes unchanged')
    print('wrap=3 wide=AMBIGUOUS impossible=CONFLICT unsupported=UNKNOWN')
    print('aligned_counter_views=2016 staging=10 total=2026')

if __name__ == '__main__':
    main()
