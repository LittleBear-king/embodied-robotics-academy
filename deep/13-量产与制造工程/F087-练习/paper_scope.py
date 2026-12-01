"""Finite fictional scope for two independent channels. No actual decisions."""
ROWS = {
    'A': (True, True),
    'B': (True, None),
    'C': (False, True),
    'D': (False, False),
    'E': (None, None),
    'F': (None, False),
}

def split(rows):
    groups = [set(), set(), set(), set()]
    for key, pair in rows.items():
        if len(pair) != 2 or any(x is not None and type(x) is not bool for x in pair):
            raise ValueError('unknown must be explicit')
        if pair == (True, True):
            groups[0].add(key)
        elif True in pair:
            groups[1].add(key)
        elif pair == (False, False):
            groups[2].add(key)
        else:
            groups[3].add(key)
    return tuple(groups)

def main():
    expected = ({'A'}, {'B','C'}, {'D'}, {'E','F'})
    output = split(ROWS)
    assert output == expected
    assert sum(map(len, output)) == len(set.union(*output)) == len(ROWS)
    expanded = dict(ROWS, G=(True,None), H=(None,None))
    assert split(expanded) == ({'A'}, {'B','C','G'}, {'D'}, {'E','F','H'})
    resolved = dict(ROWS, B=(True,True), E=(False,False))
    assert split(resolved) == ({'A','B'}, {'C'}, {'D','E'}, {'F'})
    try:
        split({'X':('maybe', False)})
    except ValueError:
        pass
    else:
        raise AssertionError('invalid synthetic state accepted')
    print('PASS: manual partitions, expanded scope keeps unknown, changing evidence reclassifies only named symbols')

if __name__ == '__main__':
    main()
