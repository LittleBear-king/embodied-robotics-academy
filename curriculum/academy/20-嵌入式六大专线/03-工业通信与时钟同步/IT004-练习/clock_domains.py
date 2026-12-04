from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Reading:
    device: str
    clock: str
    epoch: str
    count: int

    @property
    def domain(self):
        return self.device, self.clock

    @property
    def identity(self):
        return self.domain, self.epoch


@dataclass(frozen=True)
class Anchor:
    reading: Reading
    reference: tuple
    interval_us: tuple
    valid_counts: tuple


def direct(a, b, period_us):
    """Caller supplies confirmed expanded up-count and uninterrupted period."""
    if a.domain != b.domain:
        return 'domain_mismatch'
    if not a.epoch or a.epoch != b.epoch:
        return 'epoch_mismatch_or_unknown'
    if b.count < a.count:
        return 'expanded_count_decreased'
    return (b.count - a.count) * period_us


def project(value, anchor, period_us):
    if not value.epoch or value.identity != anchor.reading.identity:
        return 'anchor_source_mismatch'
    if not anchor.valid_counts[0] <= value.count <= anchor.valid_counts[1]:
        return 'outside_model'
    offset = (value.count - anchor.reading.count) * period_us
    lo, hi = anchor.interval_us
    return lo + offset, hi + offset


def bridged(a, b, anchor_a, anchor_b, period_us):
    if anchor_a.reference != anchor_b.reference:
        return 'reference_mismatch'
    pa = project(a, anchor_a, period_us)
    pb = project(b, anchor_b, period_us)
    for estimate in pa, pb:
        if isinstance(estimate, str):
            return estimate
    return pb[0] - pa[1], pb[1] - pa[0]


def narrow_delta(a, b, modulus, inclusive_cap):
    if inclusive_cap is None:
        return 'unknown_bound'
    shortest = (b - a) % modulus
    if shortest > inclusive_cap:
        return 'bound_conflict'
    if shortest + modulus <= inclusive_cap:
        return 'not_unique'
    return shortest


def verify():
    a = Reading('barcode-A', 'capture', 'old', 1200)
    b = replace(a, epoch='new', count=300)
    period = 4  # Synthetic exact µs/tick.
    ra = Anchor(replace(a, count=1000), ('observer', 'ref-1'),
                (9995, 10005), (950, 1400))
    rb = Anchor(replace(b, count=100), ('observer', 'ref-1'),
                (29998, 30002), (50, 400))
    cases = [
        ('same domain and epoch', direct(ra.reading, a, period), 800),
        ('expanded count backwards', direct(a, ra.reading, period), 'expanded_count_decreased'),
        ('same device, other clock', direct(a, replace(a, clock='gateway_rx'), period), 'domain_mismatch'),
        ('same label, other board', direct(a, replace(a, device='barcode-B'), period), 'domain_mismatch'),
        ('missing epoch', direct(a, replace(a, epoch=''), period), 'epoch_mismatch_or_unknown'),
        ('raw delta across reset', (b.count - a.count) * period, -3600),
        ('reject negative reset delta', direct(a, b, period), 'epoch_mismatch_or_unknown'),
        ('raw positive delta across reset', (2000 - a.count) * period, 3200),
        ('reject positive reset delta', direct(a, replace(b, count=2000), period), 'epoch_mismatch_or_unknown'),
        ('reject zero reset delta', direct(a, replace(b, count=1200), period), 'epoch_mismatch_or_unknown'),
        ('old projection', project(a, ra, period), (10795, 10805)),
        ('new projection', project(b, rb, period), (30798, 30802)),
        ('valid independent models', bridged(a, b, ra, rb, period), (19993, 20007)),
        ('wrong source anchor', bridged(a, b, ra, ra, period), 'anchor_source_mismatch'),
        ('reference reset', bridged(a, b, ra, replace(rb, reference=('observer', 'ref-2')), period), 'reference_mismatch'),
        ('unsupported extrapolation', bridged(a, replace(b, count=401), ra, rb, period), 'outside_model'),
        ('bounded wrap', narrow_delta(65500, 20, 65536, 65591), 56),
        ('no continuity limit', narrow_delta(65500, 20, 65536, None), 'unknown_bound'),
        ('inclusive boundary admits two', narrow_delta(65500, 20, 65536, 65592), 'not_unique'),
        ('bound excludes all', narrow_delta(65500, 20, 65536, 55), 'bound_conflict'),
    ]
    for label, observed, expected in cases:
        if observed != expected:
            raise AssertionError((label, observed, expected))
        print(f'{label}: {observed}')
    print(f'PASS: {len(cases)} deterministic cases')


if __name__ == '__main__':
    verify()
