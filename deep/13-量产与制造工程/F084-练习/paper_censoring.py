"""Fictional right-censoring example; no device access."""
from fractions import Fraction
from collections import defaultdict

CARDS = ((2, True), (2, False), (3, True), (5, False), (5, False))

def curve(cards):
    groups = defaultdict(lambda: [0, 0])
    for t, event in cards:
        if t <= 0 or type(event) is not bool:
            raise ValueError('invalid synthetic card')
        groups[t][not event] += 1
    left = len(cards)
    survival = Fraction(1)
    output = []
    for t, (events, censored) in sorted(groups.items()):
        survival *= Fraction(left - events, left)
        output.append((t, left, events, censored, survival))
        left -= events + censored
    return tuple(output)

def main():
    assert curve(CARDS) == ((2, 5, 1, 1, Fraction(4,5)),
                            (3, 3, 1, 0, Fraction(8,15)),
                            (5, 2, 0, 2, Fraction(8,15)))
    assert curve(tuple(reversed(CARDS))) == curve(CARDS)
    completed_only = tuple(row for row in CARDS if row[1])
    assert curve(completed_only)[-1][-1] == 0
    completion_is_event = tuple((t, True) for t, _ in CARDS)
    assert curve(completion_is_event)[-1][-1] == 0
    assert curve(((4, False), (6, False)))[-1][-1] == 1
    assert curve(()) == ()
    try:
        curve(((4, None),))
    except ValueError:
        pass
    else:
        raise AssertionError('unknown became a censoring record')
    print('PASS: exact 4/5 then 8/15; ties, reversible order; refuted two naive shortcuts and unknown')

if __name__ == '__main__':
    main()
