from dataclasses import dataclass, replace
from itertools import combinations

REFERENCE = ('observer', 'ref-1')


@dataclass(frozen=True)
class Stamp:
    native_domain: str
    native_epoch: str
    native_count: int
    reference: tuple | None
    interval: tuple | None

    def __post_init__(self):
        if (self.reference is None) != (self.interval is None):
            raise ValueError('reference and interval must be supplied together')
        if self.interval is not None and self.interval[0] > self.interval[1]:
            raise ValueError('reversed observation interval')


@dataclass(frozen=True)
class Sample:
    identity: tuple
    pressure_kpa: int
    sampled: Stamp | None


@dataclass(frozen=True)
class Delivery:
    identity: str
    sample: Sample
    sent: Stamp
    received: Stamp
    consumed: Stamp


def elapsed(earlier, later):
    """The named event relation already establishes causal order."""
    if earlier is None or later is None:
        return 'unknown'
    if earlier.reference is None or earlier.reference != later.reference:
        return 'unknown'
    lo = later.interval[0] - earlier.interval[1]
    hi = later.interval[1] - earlier.interval[0]
    if hi < 0:
        return 'conflict'
    return max(0, lo), hi


def classify(bounds, threshold):
    if isinstance(bounds, str):
        return bounds
    lo, hi = bounds
    if hi <= threshold:
        return 'fresh'
    if lo > threshold:
        return 'expired'
    return 'uncertain'


def evaluate(delivery):
    sample = delivery.sample.sampled
    sent, received, consumed = delivery.sent, delivery.received, delivery.consumed
    delay = elapsed(sent, received)
    queue = elapsed(received, consumed)
    arrival = elapsed(sample, received)
    age = elapsed(sample, consumed)
    # Compatible projections must admit the known event order. Compare every
    # ordered pair, not only adjacent ones; two adjacent intervals may overlap.
    chain = (sample, sent, received, consumed)
    conflict = any(elapsed(a, b) == 'conflict' for a, b in combinations(chain, 2))
    verdict = 'conflict' if conflict else classify(age, 30)
    return elapsed(sample, sent), delay, queue, arrival, age, classify(queue, 30), verdict


def point(t, ref=REFERENCE):
    return Stamp(ref[0], ref[1], t, ref, (t, t))


def projected(low, high, native_domain, native_epoch, native_count):
    return Stamp(native_domain, native_epoch, native_count, REFERENCE, (low, high))


def make_sample(label, event):
    return Sample(('pack-line-A', 'source-01', label), 80, event)


def run():
    count = 0

    def check(label, actual, expected):
        nonlocal count
        if actual != expected:
            raise AssertionError((label, actual, expected))
        count += 1

    source_a = make_sample('A', point(100))
    a1 = Delivery('A+first', source_a, point(103), point(107), point(110))
    a2 = Delivery('A+replay', source_a, point(180), point(182), point(183))
    b = Delivery('B', make_sample('B', point(180)), point(181), point(182), point(183))
    c = Delivery('C', make_sample('C', point(200)), point(201), point(225), point(227))
    d = Delivery('D', make_sample('D', point(300)), point(301), point(302), point(339))
    e = Delivery('E', make_sample('E', Stamp('source-B', 'boot-2', 50, None, None)),
                 point(410), point(412), point(413))
    f = Delivery('F', make_sample('F', point(500)), point(502), point(510), point(530))
    g = Delivery('G', make_sample('G', projected(101, 104, 'capture', 'boot-1', 55)),
                 point(110), projected(109, 116, 'rx', 'boot-3', 27),
                 projected(129, 132, 'use', 'boot-4', 18))
    cases = [
        (a1, ((3, 3), (4, 4), (3, 3), (7, 7), (10, 10), 'fresh', 'fresh')),
        (a2, ((80, 80), (2, 2), (1, 1), (82, 82), (83, 83), 'fresh', 'expired')),
        (b, ((1, 1), (1, 1), (1, 1), (2, 2), (3, 3), 'fresh', 'fresh')),
        (c, ((1, 1), (24, 24), (2, 2), (25, 25), (27, 27), 'fresh', 'fresh')),
        (d, ((1, 1), (1, 1), (37, 37), (2, 2), (39, 39), 'expired', 'expired')),
        (e, ('unknown', (2, 2), (1, 1), 'unknown', 'unknown', 'fresh', 'unknown')),
        (f, ((2, 2), (8, 8), (20, 20), (10, 10), (30, 30), 'fresh', 'fresh')),
        (g, ((6, 9), (0, 6), (13, 23), (5, 15), (25, 31), 'fresh', 'uncertain')),
    ]
    print('delivery | before send | transfer | receiver queue | arrival age | use age | naive | evidence')
    for data, expected in cases:
        actual = evaluate(data)
        check(data.identity, actual, expected)
        print(' | '.join(map(str, (data.identity, *actual))))
    check('replay uses exactly the original sample', a2.sample is a1.sample, True)
    check('replay retains native capture mark', a2.sample.sampled, point(100))
    check('replay has a distinct delivery key', a2.identity != a1.identity, True)
    check('equal value is not equal sample identity', b.sample.pressure_kpa == a2.sample.pressure_kpa and
          b.sample.identity != a2.sample.identity, True)
    check('same receive is not equal freshness', (b.received == a2.received,
                                                   evaluate(b)[-1], evaluate(a2)[-1]), (True, 'fresh', 'expired'))
    check('slow transport, fresh sample', (classify(evaluate(c)[1], 10), evaluate(c)[-1]), ('expired', 'fresh'))
    check('fast transport, expired sample', (classify(evaluate(a2)[1], 10), evaluate(a2)[-1]), ('fresh', 'expired'))
    check('missing capture not replaced by send', evaluate(replace(a1, sample=replace(source_a, sampled=None)))[-1], 'unknown')
    other_reference = ('observer', 'ref-2')
    after_restart = replace(a1, sent=point(103, other_reference),
                            received=point(107, other_reference), consumed=point(110, other_reference))
    check('same reference name different epoch',
          evaluate(after_restart), ('unknown', (4, 4), (3, 3), 'unknown', 'unknown', 'fresh', 'unknown'))
    check('impossible receiver order', evaluate(replace(a1, consumed=point(106)))[-1], 'conflict')
    bridge = projected(100, 130, 'link', 'boot-1', 80)
    non_adjacent_conflict = replace(a1, sample=replace(source_a, sampled=point(116)),
                                   sent=bridge, received=point(109), consumed=point(120))
    check('adjacent overlaps do not hide a nonadjacent contradiction', evaluate(non_adjacent_conflict)[-1], 'conflict')
    check('lower endpoint equals allowable threshold', classify((30, 31), 30), 'uncertain')
    check('upper endpoint equals allowable threshold', classify((29, 30), 30), 'fresh')
    check('lower endpoint beyond threshold', classify((31, 34), 30), 'expired')
    check('zero-width valid interval', classify((0, 0), 30), 'fresh')
    print(f'PASS: {count} deterministic cases')


if __name__ == '__main__':
    run()
