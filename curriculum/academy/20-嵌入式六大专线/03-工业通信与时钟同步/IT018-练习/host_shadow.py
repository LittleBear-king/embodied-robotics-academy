from dataclasses import dataclass, replace
from fractions import Fraction as F

REF = 'fixture-host/epoch-1'


@dataclass(frozen=True)
class Window:
    lo: int
    hi: int
    reference: str | None = REF

    def __post_init__(self):
        if self.lo > self.hi:
            raise ValueError('reversed observation window')


@dataclass(frozen=True)
class Batch:
    key: str
    data: bytes
    visible: Window
    read: Window
    read_covers_batch: bool = True
    source_membership_proven: bool = True
    contiguous_line_order: bool = True


def difference(a, b):
    if a.reference is None or a.reference != b.reference:
        return 'incomparable_reference'
    lo, hi = b.lo - a.hi, b.hi - a.lo
    if hi < 0:
        return 'contradictory_order'
    return max(0, lo), hi


def host_wait(batch):
    if not batch.read_covers_batch:
        return 'unverified_batch_pair'
    return difference(batch.visible, batch.read)


def bounds(lo_hi):
    lo, hi = lo_hi
    if lo < 0 or (hi is not None and hi < lo):
        raise ValueError('invalid nonnegative delay bounds')
    return lo, hi


def online_shadow(batch, last_delay=(0, None), between=(0, None)):
    if not batch.data:
        raise ValueError('fixture batch cannot be empty')
    if not batch.source_membership_proven or batch.visible.reference is None:
        return 'unproven_source_relation'
    dl, dh = bounds(last_delay)
    gl, gh = bounds(between)
    earliest = None if dh is None else batch.visible.lo - dh
    latest = batch.visible.hi - dl
    result = []
    for i in range(len(batch.data)):
        distance = len(batch.data) - 1 - i
        if distance and not batch.contiguous_line_order:
            result.append((None, batch.visible.hi))
        else:
            lo = (None if earliest is None or (distance and gh is None)
                  else earliest - distance * (gh or 0))
            result.append((lo, latest - distance * gl))
    return tuple(result)


def wire_to_app_age(batch, shadow):
    relation = host_wait(batch)
    if isinstance(relation, str):
        return relation
    if isinstance(shadow, str):
        return shadow
    return tuple((max(0, batch.read.lo - hi), None if lo is None else batch.read.hi - lo)
                 for lo, hi in shadow)


def by_cap(interval, cap):
    if isinstance(interval, str):
        return 'unknown'
    lo, hi = interval
    if hi is not None and hi <= cap:
        return 'guaranteed'
    if lo > cap:
        return 'over'
    return 'undetermined'


def observable_fixture(hidden, batch):
    if len(hidden) != len(batch.data) or tuple(sorted(hidden)) != hidden or hidden[-1] > batch.visible.lo:
        raise ValueError('hidden history incompatible with fixture')
    return batch


def nearest_rank_weighted(rows, probability):
    if not 0 < probability <= 1 or not rows or any(weight <= 0 for _, weight in rows):
        raise ValueError('invalid rank or weights')
    rank = F(probability) * sum(weight for _, weight in rows)
    seen = 0
    for value, weight in sorted(rows):
        seen += weight
        if seen >= rank:
            return value
    raise AssertionError('rank outside weighted population')


def interval_rank(rows, probability):
    return (nearest_rank_weighted([(lo, w) for (lo, _), w in rows], probability),
            nearest_rank_weighted([(hi, w) for (_, hi), w in rows], probability))


def point_stats(batches, by_character):
    usable = []
    total_weight = 0
    for batch in batches:
        weight = len(batch.data) if by_character else 1
        total_weight += weight
        observed = host_wait(batch)
        if isinstance(observed, tuple) and observed[0] == observed[1]:
            usable.append((observed[0], weight))
    weight = sum(w for _, w in usable)
    return (F(sum(x * w for x, w in usable), weight),
            nearest_rank_weighted(usable, F(1, 2)), F(weight, total_weight))


def p(t, reference=REF):
    return Window(t, t, reference)


def run():
    n = 0

    def check(label, observed, expected):
        nonlocal n
        if observed != expected:
            raise AssertionError((label, observed, expected))
        print(f'{label}: {observed}')
        n += 1

    exact = Batch('batch-one', b'ABC', p(100), p(120))
    worlds = ((10, 40, 70), (50, 60, 70), (45, 55, 65))
    check('different hidden histories project to identical host evidence',
          tuple(observable_fixture(w, exact) for w in worlds), (exact, exact, exact))
    check('hidden first-to-last span is not identified',
          tuple(last - first for first, _, last in worlds), (60, 20, 20))
    check('hidden last-to-host latency is not identified',
          tuple(100 - last for _, _, last in worlds), (30, 30, 35))
    check('host-visible to read with known matching batch', host_wait(exact), (20, 20))
    check('optional independent flush point splits known path',
          (difference(p(70), p(80)), difference(p(80), p(100)), difference(p(100), p(120))),
          ((10, 10), (20, 20), (20, 20)))
    check('wrong batch link makes host interval invalid',
          host_wait(replace(exact, read_covers_batch=False)), 'unverified_batch_pair')
    check('same clock name but changed epoch invalid',
          host_wait(replace(exact, read=p(120, 'fixture-host/epoch-2'))), 'incomparable_reference')
    check('negative range not turned into a fast positive result',
          host_wait(replace(exact, read=Window(96, 98))), 'contradictory_order')
    check('proved causality permits clipping a partly overlapping interval',
          host_wait(replace(exact, read=Window(98, 102))), (0, 2))

    broad = replace(exact, visible=Window(100, 102), read=Window(120, 124))
    check('direct host interval computed conservatively', host_wait(broad), (18, 24))
    check('causality alone gives no earliest line time',
          online_shadow(broad), ((None, 102), (None, 102), (None, 102)))
    check('host unknown earliest yields unknown maximum age',
          wire_to_app_age(broad, online_shadow(broad)), ((18, None),) * 3)
    shadow = online_shadow(broad, (20, 30), (10, 30))
    check('line envelope tightened by independent anchor and intervals',
          shadow, ((10, 62), (40, 72), (70, 82)))
    check('line-to-app age bounds derived for each character',
          wire_to_app_age(broad, shadow), ((58, 114), (48, 84), (38, 54)))
    check('per-character upper cap produces three distinct states',
          tuple(by_cap(b, 55) for b in wire_to_app_age(broad, shadow)),
          ('over', 'undetermined', 'guaranteed'))
    check('no maximum adjacent interval cannot invent an earliest',
          online_shadow(broad, (20, 30), (10, None)), ((None, 62), (None, 72), (70, 82)))
    check('no explicit last-to-host upper bound remains open',
          online_shadow(broad, (20, None), (10, 30)), ((None, 62), (None, 72), (None, 82)))
    check('missing continuity drops propagation but preserves independently anchored final offset',
          online_shadow(replace(broad, contiguous_line_order=False), (20, 30), (10, 30)),
          ((None, 102), (None, 102), (70, 82)))
    no_source = replace(broad, source_membership_proven=False)
    check('host wait remains valid even if source identity not proved', host_wait(no_source), (18, 24))
    check('without source identity no wire-time inference',
          online_shadow(no_source, (20, 30), (10, 30)), 'unproven_source_relation')
    check('without per-batch read binding no line-to-app extrapolation',
          wire_to_app_age(replace(broad, read_covers_batch=False), shadow), 'unverified_batch_pair')

    batches = tuple(Batch(f'batch-{i}', b'X' * qty, p(100 * i), p(100 * i + wait))
                    for i, (qty, wait) in enumerate(((3, 20), (1, 5), (6, 30), (2, 10)), 1))
    missing = Batch('unknown-eight', b'X' * 8, p(500), p(500, 'fixture-host/epoch-2'))
    check('mean, median and coverage by batch', point_stats(batches + (missing,), False), (F(65, 4), 10, F(4, 5)))
    check('mean, median and coverage by character', point_stats(batches + (missing,), True), (F(265, 12), 20, F(3, 5)))
    intervals = [((5, 7), 1), ((9, 12), 2), ((18, 24), 3), ((28, 32), 6)]
    check('conservative weighted median for uncertain but bounded observations', interval_rank(intervals, F(1, 2)), (18, 24))
    check('weighted rank near upper tail', interval_rank(intervals, F(9, 10)), (28, 32))

    try:
        online_shadow(broad, (30, 20), (10, 30))
    except ValueError as exc:
        check('reject reversed causal delay specification', str(exc), 'invalid nonnegative delay bounds')
    else:
        raise AssertionError('expected invalid delay rejection')
    print(f'PASS: {n} deterministic checks')


if __name__ == '__main__':
    run()
