"""Compare independent denominators on fictional cards only."""
from collections import defaultdict
from fractions import Fraction

# token, fictional batch, event count, eligible exposure
ROWS = (
    ('A1', 'A', 3, 30), ('A2', 'A', 3, 30),
    ('A3', 'A', 0, 30), ('A4', 'A', 0, 30),
    ('B1', 'B', 2, 5), ('B2', 'B', 0, 5),
    ('B3', 'B', 0, 5), ('B4', 'B', 0, 5),
    ('C1', 'C', None, None), ('D1', 'D', 0, 0),
)

def summarize(rows):
    groups = defaultdict(lambda: [0, 0, 0, 0, 0])
    seen = set()
    for token, batch, events, exposure in rows:
        if token in seen:
            raise ValueError('duplicate fictional token')
        seen.add(token)
        if events is not None and events < 0 or exposure is not None and exposure < 0:
            raise ValueError('negative fictional values')
        g = groups[batch]
        if events is None or exposure is None:
            g[4] += 1
        elif exposure == 0:
            if events:
                raise ValueError('event with zero eligible exposure')
        else:
            g[0] += events
            g[1] += exposure
            g[2] += bool(events)
            g[3] += 1
    return dict(groups)

def describe(values):
    events, exposed, marked, units, missing = values
    return (Fraction(events, exposed) if exposed else None,
            Fraction(marked, units) if units else None, missing)

def main():
    groups = summarize(ROWS)
    # Independent manual expected fractions, no computations shared with aggregator.
    assert describe(groups['A']) == (Fraction(1, 20), Fraction(1, 2), 0)
    assert describe(groups['B']) == (Fraction(1, 10), Fraction(1, 4), 0)
    assert describe(groups['C']) == (None, None, 1)
    assert describe(groups['D']) == (None, None, 0)
    assert groups == summarize(reversed(ROWS))
    # Fixed cumulative counts: deleting a positive exposure from an eligible zero-event
    # item changes the denominator. Missing is not classified as zero events.
    revised = tuple((k, m, v, None if k == 'A4' else h) for k,m,v,h in ROWS)
    assert describe(summarize(revised)['A']) == (Fraction(1, 15), Fraction(2, 3), 1)
    for invalid in (ROWS + (ROWS[0],), (('E1', 'E', 1, 0),)):
        try:
            summarize(invalid)
        except ValueError:
            pass
        else:
            raise AssertionError('invalid synthetic rows accepted')
    print('PASS: reversed rankings, missing and zero exposure separated, hand-derived fractions and invalid cases')

if __name__ == '__main__':
    main()
