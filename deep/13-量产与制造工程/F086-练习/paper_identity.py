"""Paper-only chain; no product disposition or device access."""
EVENTS = (
    ('R1', 'A0', 'receive', None),
    ('I1', 'A0', 'inspect', 'R1'),
    ('C1', 'A1', 'derive', 'I1'),
    ('I2', 'A1', 'inspect', 'C1'),
    ('S1', 'A1', 'file', 'I2'),
)
KINDS = {'receive', 'inspect', 'derive', 'file'}

def trace(records):
    seen, head = {}, {}
    for key, obj, kind, parent in records:
        if key in seen or kind not in KINDS:
            raise ValueError('bad event identity/type')
        if kind == 'receive':
            valid = parent is None and obj not in head
        elif parent not in seen:
            valid = False
        else:
            old_obj, old_kind, _ = seen[parent]
            valid = head[old_obj] == parent and (
                (kind == 'derive' and old_obj != obj and obj not in head and old_kind == 'inspect')
                or (old_obj == obj and ((kind == 'inspect' and old_kind in ('receive','derive'))
                                       or (kind == 'file' and old_kind == 'inspect')))
            )
        if not valid:
            raise ValueError('unproved chain')
        seen[key] = (obj, kind, parent)
        head[obj] = key
    return seen, head

def main():
    entries, heads = trace(EVENTS)
    assert heads == {'A0':'I1', 'A1':'S1'}
    assert entries['C1'] == ('A1','derive','I1')
    assert entries['R1'] == ('A0','receive',None)
    assert entries['S1'] == ('A1','file','I2')
    for invalid in (EVENTS[:3] + (('FILE','A1','file','I1'),),
                    EVENTS[:3] + (('FILE','A1','file','C1'),),
                    EVENTS + (EVENTS[1],), tuple(reversed(EVENTS))):
        try:
            trace(invalid)
        except ValueError:
            pass
        else:
            raise AssertionError('invalid synthetic chain accepted')
    print('PASS: hand-derived parent chain and retained old identity; no cross-version inspection or duplicate')

if __name__ == '__main__':
    main()
