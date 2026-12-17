"""Offline, fictional paper archive with sealed cards; no external inputs."""
from itertools import product

TILES = ('seal', 'wait', 'unknown')
STATES = ('open', 'pending', 'closed')

def expand(trace, require_seal):
    opened = {(0, 'open')}
    rows = []
    for tick, tile in enumerate(trace, 1):
        nxt = set()
        for _, old in opened:
            if old == 'closed':
                after = ('closed',)
            elif tile == 'seal':
                after = ('closed',) if old == 'pending' else ('pending',)
            elif tile == 'wait':
                after = (old,)
            else:
                after = (old,) if require_seal else (old, 'closed')
            for new in after:
                nxt.add((tick, new))
                if old != 'closed' and new == 'closed' and not (old == 'pending' and tile == 'seal'):
                    rows.append((tick, old, tile))
        opened = nxt
    return frozenset(state for _, state in opened), frozenset(rows)

def brute(trace, require_seal):
    end = set()
    bad = set()
    table = {
        ('open', 'seal'): ('pending',), ('pending', 'seal'): ('closed',),
        ('open', 'wait'): ('open',), ('pending', 'wait'): ('pending',),
        ('open', 'unknown'): ('open',), ('pending', 'unknown'): ('pending',),
    }
    if not require_seal:
        table[('open', 'unknown')] = ('open','closed')
        table[('pending', 'unknown')] = ('pending','closed')
    for size in range(1, len(trace)+1):
        for tail in product(STATES, repeat=size):
            path = ('open',) + tail
            if all((a == 'closed' and b == 'closed') or b in table.get((a,t),())
                   for a,t,b in zip(path, trace[:size], tail)):
                if size == len(trace):
                    end.add(path[-1])
                if path[-2] != 'closed' and tail[-1] == 'closed' and (path[-2],trace[size-1]) != ('pending','seal'):
                    bad.add((size,path[-2],trace[size-1]))
    return frozenset(end or ({'open'} if not trace else set())), frozenset(bad)

def require(ok):
    if not ok:
        raise RuntimeError('WM088 check failed')

def main():
    comparisons = 0
    for n in range(6):
        for trace in product(TILES, repeat=n):
            clean = expand(trace, True)
            weak = expand(trace, False)
            require(clean == brute(trace, True) and weak == brute(trace, False))
            require(not clean[1])
            comparisons += 2
    require(expand(('unknown',), False) == ({'closed','open'},{(1,'open','unknown')}))
    require(expand(('seal','seal'),True) == ({'closed'},set()))
    require(expand(('wait',)*5,True) == ({'open'},set()))
    print('paired rule comparisons:', comparisons)
    print('one-card violation: open, unknown, closed')
    print('two seals close; five waits preserve safety without closing')
if __name__ == '__main__':
    main()
