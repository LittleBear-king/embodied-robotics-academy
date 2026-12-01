"""Separate fictional line-window evidence from fictional lifetime-window evidence."""

CASES = (
    ('P', 'v1', 'v1', 'seen', 'absent'),
    ('Q', 'v1', 'v1', 'absent', 'seen'),
    ('R', 'v1', 'v1', 'absent', None),
    ('S', 'v1', 'v2', 'absent', 'absent'),
    ('T', 'v2', 'v2', None, 'absent'),
)

def scoped(rows, revision):
    line, long = {}, {}
    used = set()
    for card, left, right, a, b in rows:
        if card in used:
            raise ValueError('duplicate identity')
        used.add(card)
        if a not in ('seen', 'absent', None) or b not in ('seen', 'absent', None):
            raise ValueError('invalid paper state')
        line[card] = a if left == revision else None
        long[card] = b if right == revision else None
    return line, long

def main():
    expected_line = dict(P='seen', Q='absent', R='absent', S='absent', T=None)
    expected_long = dict(P='absent', Q='seen', R=None, S=None, T=None)
    assert scoped(CASES,'v1') == (expected_line, expected_long)
    assert scoped(reversed(CASES),'v1') == (expected_line, expected_long)
    changed = tuple((k, l, r, 'seen' if k == 'Q' else a, b)
                    for k,l,r,a,b in CASES)
    new_line, new_long = scoped(changed, 'v1')
    assert new_line['Q'] == new_long['Q'] == 'seen'
    assert new_long == expected_long
    assert scoped(CASES,'v2')[1] == dict(P=None,Q=None,R=None,S='absent',T='absent')
    try:
        scoped(CASES + (CASES[0],),'v1')
    except ValueError:
        pass
    else:
        raise AssertionError('duplicate accepted')
    print('PASS: two independent evidence domains, opposite readings allowed, missing and revision mismatch not inferred')

if __name__ == '__main__':
    main()
