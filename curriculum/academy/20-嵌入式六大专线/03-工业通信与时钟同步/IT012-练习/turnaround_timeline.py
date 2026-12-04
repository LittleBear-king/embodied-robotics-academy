from dataclasses import dataclass
from fractions import Fraction as F

REFERENCE = ('teach-line', 'epoch-1')


@dataclass(frozen=True)
class Stamp:
    lo: int | F
    hi: int | F
    reference: tuple | None = REFERENCE

    def __post_init__(self):
        if self.lo > self.hi:
            raise ValueError('reversed interval')


def character_boundaries(queue_at, first_start, bit_us, frames, *, data=8,
                         parity=0, stops=1, inter_character=0):
    if (queue_at > first_start or bit_us <= 0 or frames < 1 or
            data not in (7, 8) or parity not in (0, 1) or stops not in (1, 2)
            or inter_character < 0):
        raise ValueError('invalid classroom transmission plan')
    bit_us = F(bit_us)
    length = (1 + data + parity + stops) * bit_us
    final_transfer = first_start + (frames - 1) * (length + inter_character)
    final_stop_ends = final_transfer + length
    return queue_at, first_start, final_transfer, final_stop_ends - stops * bit_us, final_stop_ends


def order(early, late, margin=0):
    if early is None or late is None or early.reference is None or early.reference != late.reference:
        return 'unknown', None
    lo = late.lo - early.hi - margin
    hi = late.hi - early.lo - margin
    return ('guaranteed' if lo >= 0 else 'violated' if hi < 0 else 'uncertain'), (lo, hi)


def inspect(end, released, ready, peer, hold=0):
    return (order(end, released, hold), order(released, peer), order(ready, peer))


def classify(final):
    states = {s for s, _ in final}
    if 'violated' in states:
        return 'violated'
    if 'unknown' in states:
        return 'unknown'
    if 'uncertain' in states:
        return 'uncertain'
    return 'guaranteed'


def interval_delay(delay):
    lo, hi = delay
    if not 0 <= lo <= hi:
        raise ValueError('invalid delay bounds')
    return lo, hi


def project(request, release_delay, receive_settle):
    dl, dh = interval_delay(release_delay)
    sl, sh = interval_delay(receive_settle)
    release = Stamp(request.lo + dl, request.hi + dh, request.reference)
    reception = Stamp(release.lo + sl, release.hi + sh, release.reference)
    return release, reception


def request_window(end, peer, release_delay, receive_settle, hold=0,
                   early_jitter=0, late_jitter=0):
    dl, dh = interval_delay(release_delay)
    _, sh = interval_delay(receive_settle)
    if min(hold, early_jitter, late_jitter) < 0:
        raise ValueError('negative guard or scheduling uncertainty')
    if end.reference is None or end.reference != peer.reference:
        return 'unknown'
    lo = end.hi + hold - dl + early_jitter
    hi = min(peer.lo - dh, peer.lo - dh - sh) - late_jitter
    return (lo, hi) if lo <= hi else 'no_guaranteed_window'


def point(t):
    return Stamp(t, t)


def run():
    n = 0

    def check(name, actual, expected):
        nonlocal n
        if actual != expected:
            raise AssertionError((name, actual, expected))
        print(f'{name}: {actual}')
        n += 1

    def raises(name, f, expected):
        try:
            f()
        except ValueError as exc:
            check(name, str(exc), expected)
        else:
            raise AssertionError((name, 'expected rejection'))

    check('two 8N1 characters; queue, first start, final transfer, stop start, stop end',
          character_boundaries(0, 10, 10, 2), (0, 10, 110, 200, 210))
    check('extra inter-character idle changes shift completion',
          character_boundaries(0, 10, 10, 2, inter_character=15), (0, 10, 125, 215, 225))
    check('8E1 adds one bit per character',
          character_boundaries(0, 10, 10, 2, parity=1), (0, 10, 120, 220, 230))
    check('8N2 same duration, different stop coverage',
          character_boundaries(0, 10, 10, 2, stops=2), (0, 10, 120, 210, 230))
    check('fractional bit time no rounding',
          character_boundaries(0, 0, F(625, 72), 2), (0, 0, F(3125, 36), F(11875, 72), F(3125, 18)))
    peer = Stamp(224, 226)
    cases = [
        ('nominal positive room', point(210), Stamp(213, 215), Stamp(216, 219), peer,
         ('guaranteed', 'guaranteed', 'guaranteed')),
        ('queue acceptance not full transmission', point(210), Stamp(1, 3), Stamp(4, 7), peer,
         ('violated', 'guaranteed', 'guaranteed')),
        ('register-empty triggered release definitely clips', point(210), Stamp(111, 113), Stamp(114, 117), peer,
         ('violated', 'guaranteed', 'guaranteed')),
        ('data complete but stop clipped', point(210), point(208), point(211), point(224),
         ('violated', 'guaranteed', 'guaranteed')),
        ('release and stop-end overlap', Stamp(209, 211), Stamp(210, 212), Stamp(213, 216), peer,
         ('uncertain', 'guaranteed', 'guaranteed')),
        ('release and reception too late', point(210), point(228), point(231), peer,
         ('guaranteed', 'violated', 'violated')),
        ('line free but receiver not ready', point(210), point(214), point(229), peer,
         ('guaranteed', 'guaranteed', 'violated')),
        ('inclusive equality', point(210), point(210), point(224), point(224),
         ('guaranteed', 'guaranteed', 'guaranteed')),
        ('same ticks in different reference epoch', point(210), point(214), point(229),
         Stamp(224, 224, ('teach-line', 'epoch-2')), ('guaranteed', 'unknown', 'unknown')),
        ('missing end evidence leaves other gates intact', None, point(214), point(219), peer,
         ('unknown', 'guaranteed', 'guaranteed')),
    ]
    for name, end, rel, rec, need, expected in cases:
        outcome = inspect(end, rel, rec, need)
        check(name, tuple(status for status, bounds in outcome), expected)
        print('  margins:', outcome, '; aggregate:', classify(outcome))

    check('known clipping not masked by missing peer evidence',
          classify(inspect(point(210), point(208), point(211), None)), 'violated')
    check('straddling margin is not a positive guarantee', order(Stamp(209, 211), Stamp(210, 212)),
          ('uncertain', (-1, 3)))
    check('explicit nonzero hold rejects equality', inspect(point(210), point(210), point(224), point(224), hold=1)[0],
          ('violated', (-1, -1)))
    delays, settle = (1, 3), (3, 4)
    release, ready = project(point(212), delays, settle)
    check('request is not actual release or ready', (release, ready), (Stamp(213, 215), Stamp(216, 219)))
    check('propagated bounded margins', inspect(Stamp(209, 211), release, ready, peer),
          (('guaranteed', (2, 6)), ('guaranteed', (9, 13)), ('guaranteed', (5, 10))))
    check('request uncertainty propagated to both boundaries', project(Stamp(211, 213), delays, settle),
          (Stamp(212, 216), Stamp(215, 220)))
    end = Stamp(209, 211)
    check('request intersection', request_window(end, peer, delays, settle), (210, 217))
    check('planning jitter shrinks both ends',
          request_window(end, peer, delays, settle, early_jitter=1, late_jitter=2), (211, 215))
    check('guard only moves earliest', request_window(end, peer, delays, settle, hold=2), (212, 217))
    check('constraints yield empty window', request_window(end, Stamp(215, 217), delays, settle), 'no_guaranteed_window')
    check('unmapped peer period is not the same reference', request_window(end, Stamp(224, 226, None), delays, settle), 'unknown')
    check('zero-delay baseline', request_window(end, peer, (0, 0), (0, 0)), (211, 224))
    for boundary in (210, 217):
        check(f'exact request edge {boundary} meets all gates',
              classify(inspect(end, *project(point(boundary), delays, settle), peer)), 'guaranteed')
    check('request before feasible interval not sufficiently supported',
          classify(inspect(end, *project(point(209), delays, settle), peer)), 'uncertain')
    check('request after feasible interval not sufficiently supported',
          classify(inspect(end, *project(point(218), delays, settle), peer)), 'uncertain')
    raises('illegal negative delay', lambda: project(point(212), (-1, 3), settle), 'invalid delay bounds')
    raises('illegal empty shift plan', lambda: character_boundaries(0, 10, 10, 0), 'invalid classroom transmission plan')
    print(f'PASS: {n} deterministic checks')


if __name__ == '__main__':
    run()
