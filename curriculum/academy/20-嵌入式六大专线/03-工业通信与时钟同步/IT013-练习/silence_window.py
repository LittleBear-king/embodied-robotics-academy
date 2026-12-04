from dataclasses import dataclass
from fractions import Fraction as F

REF = ('synthetic-observer', 'epoch-1')


@dataclass(frozen=True)
class Time:
    lo: int | F
    hi: int | F
    ref: tuple | None = REF

    def __post_init__(self):
        if self.lo > self.hi:
            raise ValueError('invalid time interval')


@dataclass(frozen=True)
class Silence:
    kind: str
    lower: int | F | None = None
    upper: int | F | None = None
    reason: str = ''


def compatible(a, b):
    return a.ref is not None and a.ref == b.ref


def frame_end(start, pace, *, width=8, parity=0, stops=1):
    p_lo, p_hi = pace
    if not 0 < p_lo <= p_hi or width not in (7, 8) or parity not in (0, 1) or stops not in (1, 2):
        raise ValueError('invalid classroom format or bit pace')
    count = 1 + width + parity + stops
    return Time(start.lo + count * p_lo, start.hi + count * p_hi, start.ref)


def exact_model(value, start, following, pace, stops=1):
    """Hand-selected classroom waveform, with a high plateau ending at the next start."""
    if not 0 <= value <= 255:
        raise ValueError('not an eight-bit value')
    end = frame_end(point(start), (pace, pace), stops=stops).lo
    if following < end:
        raise ValueError('overlapping model frames')
    bits = (0,) + tuple((value >> i) & 1 for i in range(8)) + (1,) * stops
    high_suffix = 0
    for cell in reversed(bits):
        if cell == 0:
            break
        high_suffix += 1
    return end, following - end, following - (end - high_suffix * pace)


def complete(end, next_start, *, adjacent, covered):
    if not compatible(end, next_start):
        return Silence('unknown', reason='incomparable_clock')
    if not adjacent or not covered:
        return Silence('unknown', reason='adjacency_or_coverage_unproved')
    lo = next_start.lo - end.hi
    hi = next_start.hi - end.lo
    if hi < 0:
        return Silence('conflict', reason='order_impossible')
    return Silence('complete', max(0, lo), hi)


def right_censored(end, until, *, covered, no_start_detected):
    if not compatible(end, until):
        return Silence('unknown', reason='incomparable_clock')
    if until.lo < end.hi:
        return Silence('unknown', reason='stop_end_not_proven_covered')
    if not covered or not no_start_detected:
        return Silence('unknown', reason='no_continuous_quiet_evidence')
    return Silence('right_censored', until.lo - end.hi)


def left_censored(start_of_window, next_start, *, after_prior_end, covered):
    if not compatible(start_of_window, next_start):
        return Silence('unknown', reason='incomparable_clock')
    if not after_prior_end or not covered or next_start.lo < start_of_window.hi:
        return Silence('unknown', reason='prefix_quiet_unproved')
    return Silence('left_censored', next_start.lo - start_of_window.hi)


def threshold(evidence, minimum=35):
    if minimum < 0:
        raise ValueError('negative gap threshold')
    if evidence.lower is None:
        return evidence.kind
    if evidence.lower >= minimum:
        return 'satisfies'
    if evidence.upper is not None and evidence.upper < minimum:
        return 'below'
    return 'undetermined'


def point(t):
    return Time(t, t)


def run():
    checks = 0

    def check(tag, observed, expected):
        nonlocal checks
        if observed != expected:
            raise AssertionError((tag, observed, expected))
        print(f'{tag}: {observed}')
        checks += 1

    check('96 high data plus stop and actual silence', exact_model(0x96, 100, 230, 10), (200, 30, 50))
    check('16 shorter plateau, same gap', exact_model(0x16, 100, 230, 10), (200, 30, 40))
    check('two stops shift endpoint without moving plateau', exact_model(0x96, 100, 230, 10, 2), (210, 20, 50))
    check('8E2 classroom length', frame_end(point(100), (10, 10), parity=1, stops=2), point(220))
    check('uncertain baud maps to conservative end interval',
          frame_end(Time(99, 101), (F(99, 10), F(101, 10))), Time(198, 202))
    check('fractional bit time carried', frame_end(point(0), (F(625, 72), F(625, 72))), point(F(3125, 36)))

    rows = [
        ('plateau 50 not an actual gap 50', complete(point(200), point(230), adjacent=True, covered=True),
         Silence('complete', 30, 30), 'below'),
        ('inclusive exact threshold', complete(point(200), point(235), adjacent=True, covered=True),
         Silence('complete', 35, 35), 'satisfies'),
        ('just below threshold', complete(point(200), point(234), adjacent=True, covered=True),
         Silence('complete', 34, 34), 'below'),
        ('bounded endpoints straddle threshold', complete(Time(200, 201), Time(234, 236), adjacent=True, covered=True),
         Silence('complete', 33, 36), 'undetermined'),
        ('uncertain frame width stays in model', complete(Time(198, 202), Time(229, 231), adjacent=True, covered=True),
         Silence('complete', 27, 33), 'below'),
        ('proven adjacency clips uncertainty, not negative absolute value', complete(Time(200, 202), Time(200, 203), adjacent=True, covered=True),
         Silence('complete', 0, 3), 'below'),
        ('zero gap at identical boundaries', complete(point(200), point(200), adjacent=True, covered=True),
         Silence('complete', 0, 0), 'below'),
        ('contradiction rather than zero', complete(Time(200, 202), Time(192, 197), adjacent=True, covered=True),
         Silence('conflict', reason='order_impossible'), 'conflict'),
        ('adjacency required even when times compare', complete(point(200), point(240), adjacent=False, covered=True),
         Silence('unknown', reason='adjacency_or_coverage_unproved'), 'unknown'),
        ('observer gap invalidates full interval', complete(point(200), point(240), adjacent=True, covered=False),
         Silence('unknown', reason='adjacency_or_coverage_unproved'), 'unknown'),
        ('identical named observer but other epoch', complete(point(200), Time(235, 235, (REF[0], 'epoch-2')), adjacent=True, covered=True),
         Silence('unknown', reason='incomparable_clock'), 'unknown'),
        ('right-end long quiet does not identify next start', right_censored(point(200), point(240), covered=True, no_start_detected=True),
         Silence('right_censored', 40), 'satisfies'),
        ('right-end inclusive minimum proof', right_censored(point(200), point(235), covered=True, no_start_detected=True),
         Silence('right_censored', 35), 'satisfies'),
        ('right-end short quiet cannot prove failure', right_censored(point(200), point(234), covered=True, no_start_detected=True),
         Silence('right_censored', 34), 'undetermined'),
        ('record cut in stop', right_censored(point(200), point(195), covered=True, no_start_detected=True),
         Silence('unknown', reason='stop_end_not_proven_covered'), 'unknown'),
        ('overlap cannot show cutoff beyond stop', right_censored(Time(198, 202), Time(199, 203), covered=True, no_start_detected=True),
         Silence('unknown', reason='stop_end_not_proven_covered'), 'unknown'),
        ('cutoff uncertainty uses its earliest bound', right_censored(Time(198, 202), Time(239, 241), covered=True, no_start_detected=True),
         Silence('right_censored', 37), 'satisfies'),
        ('right-end blind period', right_censored(point(200), point(240), covered=False, no_start_detected=True),
         Silence('unknown', reason='no_continuous_quiet_evidence'), 'unknown'),
        ('right-end absence, recognition unproved', right_censored(point(200), point(240), covered=True, no_start_detected=False),
         Silence('unknown', reason='no_continuous_quiet_evidence'), 'unknown'),
        ('left-end confirmed quiet', left_censored(point(300), point(338), after_prior_end=True, covered=True),
         Silence('left_censored', 38), 'satisfies'),
        ('left-end high alone is not quiet', left_censored(point(300), point(338), after_prior_end=False, covered=True),
         Silence('unknown', reason='prefix_quiet_unproved'), 'unknown'),
        ('left-end short proof has no upper bound', left_censored(point(300), point(325), after_prior_end=True, covered=True),
         Silence('left_censored', 25), 'undetermined'),
    ]
    for tag, proof, expected, result in rows:
        check(tag, (proof, threshold(proof)), (expected, result))
    check('unknown not coerced into zero', threshold(Silence('unknown'), 0), 'unknown')
    check('zero is real when endpoints prove it', threshold(Silence('complete', 0, 0), 0), 'satisfies')
    print(f'PASS: {checks} deterministic cases')


if __name__ == '__main__':
    run()
