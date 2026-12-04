from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product

NS = 10**9
PPM = 10**6


@dataclass(frozen=True)
class Split:
    prescale: int
    propagation: int
    phase1: int
    phase2: int
    jump: int

    @property
    def total(self):
        return 1 + self.propagation + self.phase1 + self.phase2

    @property
    def before(self):
        return self.propagation + self.phase1


@dataclass(frozen=True)
class Metrics:
    quantum_ns: F
    total_quanta: int
    sample_quanta: int
    nominal_bit_ns: F
    nominal_bps: F
    sample_fraction: F
    sample_ns: F
    after_sample_ns: F
    nominal_jump_ns: F
    propagation_ns: F | None


def valid_split(s):
    p, a, b, c, j = s.prescale, s.propagation, s.phase1, s.phase2, s.jump
    return (all(type(x) is int for x in (p, a, b, c, j))
            and 1 <= p <= 16 and 1 <= a <= 8 and 1 <= b <= 8 and 2 <= c <= 8
            and 8 <= s.total <= 25 and 1 <= j <= min(4, b, c))


def geometry(hz, prescale, before, after, jump, prop=None):
    if hz <= 0:
        raise ValueError('positive classroom clock required')
    tq = F(prescale * NS, hz)
    total, sample = 1 + before + after, 1 + before
    return Metrics(tq, total, sample, tq * total, F(hz, prescale * total),
                   F(sample, total), sample * tq, after * tq, jump * tq,
                   prop * tq if prop is not None else None)


def timing(hz, split):
    if not valid_split(split):
        raise ValueError('invalid synthetic segment constraints')
    return geometry(hz, split.prescale, split.before, split.phase2, split.jump, split.propagation)


def raw_values(raw, fields):
    if len(raw) != fields or any(type(k) is not int or k < 0 for k in raw):
        raise ValueError('invalid synthetic encoding')
    return tuple(x + 1 for x in raw)


def split_from_raw(raw):
    value = Split(*raw_values(raw, 5))
    if not valid_split(value):
        raise ValueError('invalid synthetic segment constraints')
    return value


def split_to_raw(value):
    if not valid_split(value):
        raise ValueError('invalid synthetic segment constraints')
    return tuple(x - 1 for x in (value.prescale, value.propagation, value.phase1, value.phase2, value.jump))


def merged_from_raw(hz, raw):
    p, pre, after, j = raw_values(raw, 4)
    possibilities = tuple((a, pre - a) for a in range(1, 9)
                          if valid_split(Split(p, a, pre - a, after, j)))
    if not possibilities:
        raise ValueError('invalid synthetic segment constraints')
    return geometry(hz, p, pre, after, j), possibilities


def exact_search(hz, requested, sample, jump, forced_total=None):
    if hz <= 0 or requested <= 0 or not 0 < sample < 1:
        raise ValueError('invalid search target')
    possibilities = []
    for p, a, b, c in product(range(1, 17), range(1, 9), range(1, 9), range(2, 9)):
        candidate = Split(p, a, b, c, jump)
        n = candidate.total
        if (forced_total is None or n == forced_total) and hz == requested * p * n:
            if valid_split(candidate) and F(1 + candidate.before, n) == sample:
                possibilities.append(candidate)
    return tuple(possibilities)


def envelope(hz, split, allowance_ppm):
    if not 0 <= allowance_ppm < PPM:
        raise ValueError('invalid fractional clock bound')
    nominal = timing(hz, split)
    e = F(allowance_ppm, PPM)
    return ((hz * (1 - e), hz * (1 + e)),
            (nominal.nominal_bps * (1 - e), nominal.nominal_bps * (1 + e)),
            (nominal.nominal_bit_ns / (1 + e), nominal.nominal_bit_ns / (1 - e)),
            (nominal.sample_ns / (1 + e), nominal.sample_ns / (1 - e)))


def relative_drift(steps, a, b):
    if steps < 0:
        raise ValueError('negative count of free-running bits')
    return steps * max(abs(a[0] - b[1]), abs(a[1] - b[0]))


def sample_window(sample, opening, closing, *, comparable=True):
    if not comparable:
        return 'unknown_reference'
    if any(lo > hi for lo, hi in (sample, opening, closing)) or opening[0] > closing[1]:
        return 'contradictory_window'
    if sample[0] >= opening[1] and sample[1] <= closing[0]:
        return 'guaranteed_in_synthetic_window'
    if sample[1] < opening[0] or sample[0] > closing[1]:
        return 'outside_synthetic_window'
    return 'undetermined'


def run():
    n = 0
    hz = 48_000_000
    a, b, c = Split(6, 5, 6, 4, 2), Split(8, 4, 4, 3, 2), Split(6, 6, 6, 3, 2)

    def check(label, got, want):
        nonlocal n
        if got != want:
            raise AssertionError((label, got, want))
        print(f'{label}: {got}')
        n += 1

    first = timing(hz, a)
    check('A independent gold: rates, fractions and ns', first, Metrics(125, 16, 12, 2000, 500000, F(3, 4), 1500, 500, 250, 625))
    check('cumulative boundary positions independent from lengths',
          tuple(first.quantum_ns * i for i in (1, 1 + a.propagation, first.sample_quanta, a.total)),
          (125, 750, 1500, 2000))
    check('sample ratio also one minus post-sample fraction', 1 - F(a.phase2, a.total), F(3, 4))
    check('ns and seconds reciprocity', first.nominal_bps * first.nominal_bit_ns, NS)
    check('B same nominal sample point and bitrate, different grid',
          timing(hz, b), Metrics(F(500, 3), 12, 9, 2000, 500000, F(3, 4), 1500, 500, F(1000, 3), F(2000, 3)))
    check('C same rate, later point and shorter post-sample interval',
          timing(hz, c), Metrics(125, 16, 13, 2000, 500000, F(13, 16), 1625, 375, 250, 750))
    check('independent forward encoding vector', split_from_raw((5, 4, 5, 3, 1)), a)
    check('independent reverse encoding vector', split_to_raw(a), (5, 4, 5, 3, 1))
    check('zero raw propagation is nonzero functional segment', split_from_raw((3, 0, 3, 1, 0)).propagation, 1)
    geom, splits = merged_from_raw(hz, (5, 10, 3, 1))
    check('merged metadata proves geometry but not propagation slot', geom,
          Metrics(125, 16, 12, 2000, 500000, F(3, 4), 1500, 500, 250, None))
    check('six valid decompositions are candidates, not a measurement',
          splits, ((3, 8), (4, 7), (5, 6), (6, 5), (7, 4), (8, 3)))
    check('decoding raw prescaler as functional would misstate bit rate',
          timing(hz, Split(5, 5, 6, 4, 2)).nominal_bps, 600000)

    options = exact_search(hz, 500000, F(3, 4), 2)
    check('more than one exact integer lattice', {s.total for s in options}, {8, 12, 16})
    check('two independent settings both found', (a in options, b in options, c in options), (True, True, False))
    check('integer prescaler cannot hit requested rate at exactly 20 tq',
          exact_search(hz, 500000, F(3, 4), 2, forced_total=20), ())
    check('every emitted candidate independently evaluated',
          all(timing(hz, item).nominal_bps == 500000 and timing(hz, item).sample_fraction == F(3, 4)
              for item in options), True)

    f, rates, times, samples = envelope(hz, a, 100)
    check('100ppm synthetic clock frequency endpoints', f, (47_995_200, 48_004_800))
    check('rate follows frequency directly', rates, (499950, 500050))
    check('bit durations invert frequency endpoints', times, (F(20_000_000, 10001), F(20_000_000, 9999)))
    check('absolute sample changes without rewriting sample fraction', samples,
          (F(15_000_000, 10001), F(15_000_000, 9999)))
    check('ten unresynchronized toy bit boundaries', relative_drift(10, times, times), F(400000000, 99999999))
    no_tol = envelope(hz, a, 0)
    check('zero tolerance yields a single sample coordinate', no_tol[-1], (1500, 1500))
    check('zero relative drift in identical exact branches', relative_drift(10, no_tol[2], no_tol[2]), 0)
    check('bounded sample lies inside conservative opening-and-closing',
          sample_window(samples, (1300, 1400), (1600, 1700)), 'guaranteed_in_synthetic_window')
    check('overlap does not guarantee valid sample', sample_window(samples, (1499, 1501), (1700, 1800)), 'undetermined')
    check('all plausible samples too early', sample_window(samples, (1520, 1540), (1700, 1800)), 'outside_synthetic_window')
    check('closed boundary of the classroom rule', sample_window((1400, 1600), (1300, 1400), (1600, 1700)),
          'guaranteed_in_synthetic_window')
    check('wrong time reference cannot be compared',
          sample_window(samples, (1300, 1400), (1600, 1700), comparable=False), 'unknown_reference')

    for label, call in (
        ('negative raw encoding', lambda: split_from_raw((-1, 4, 5, 3, 1))),
        ('jump beyond classroom phase policy', lambda: timing(hz, Split(6, 6, 6, 3, 4))),
        ('impossible merged pre-sample decomposition', lambda: merged_from_raw(hz, (5, 17, 3, 1))),
        ('unusable clock source', lambda: timing(0, a)),
        ('tolerance cannot include zero frequency', lambda: envelope(hz, a, 1_000_000)),
    ):
        try:
            call()
        except ValueError:
            check(label, 'rejected', 'rejected')
        else:
            raise AssertionError(label)
    print(f'PASS: {n} deterministic checks')


if __name__ == '__main__':
    run()
