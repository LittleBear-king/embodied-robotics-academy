from collections import deque
from dataclasses import dataclass, replace
from fractions import Fraction as F


@dataclass(frozen=True)
class Production:
    identity: int
    direction: str
    payload: bytes


@dataclass(frozen=True)
class Mirror:
    identity: int
    direction: str
    original_size: int
    prefix: bytes


@dataclass(frozen=True)
class Observe:
    production: tuple
    filtered: tuple
    dropped: tuple
    delivered: tuple
    pending: tuple

    def conservation(self):
        mirrored = tuple(r.identity for r in self.delivered + self.pending)
        assigned = self.filtered + self.dropped + mirrored
        return sorted(assigned) == sorted(self.production)


def shared_consumer(source, give_to_monitor):
    """Hypothetical consuming queue, not a model of a real driver API."""
    available = deque(source)
    control, monitor = [], []
    while available:
        item = available.popleft()
        owner = monitor if item.identity in give_to_monitor else control
        owner.append(item.identity)
    return tuple(control), tuple(monitor)


def copied_observation(source, slots, drains_after, *, selected=None, clip=10, finalize=False):
    """Pure deterministic buffer simulation. No blocking, files, or real time."""
    if slots < 0 or clip < 0 or any(n < 0 for n in drains_after.values()):
        raise ValueError('invalid observer bounds')
    queue = deque()
    control, filtered, dropped, delivered = [], [], [], []

    def drain(count):
        for _ in range(min(count, len(queue))):
            delivered.append(queue.popleft())

    for item in source:
        control.append(item.identity)
        if selected is not None and item.identity not in selected:
            filtered.append(item.identity)
        elif len(queue) >= slots:
            dropped.append(item.identity)
        else:
            queue.append(Mirror(item.identity, item.direction, len(item.payload), item.payload[:clip]))
        drain(drains_after.get(item.identity, 0))
    if finalize:
        drain(len(queue))
    result = Observe(tuple(control), tuple(filtered), tuple(dropped), tuple(delivered), tuple(queue))
    if not result.conservation():
        raise AssertionError('observer accounting disagrees with the virtual production stream')
    return result


def mean_budget(rate, fixed_ns, ns_per_byte, average_bytes, record_bytes):
    if min(rate, fixed_ns, ns_per_byte, average_bytes, record_bytes) < 0:
        raise ValueError('negative budget input')
    per_event = fixed_ns + ns_per_byte * average_bytes
    attention_fraction = F(per_event * rate, 10**9)
    return per_event, attention_fraction, record_bytes * rate


def control_window(base_us, deadline_us, count, per_event_ns):
    if min(base_us, deadline_us, count, per_event_ns) < 0:
        raise ValueError('negative control-window input')
    total = base_us + F(count * per_event_ns, 1000)
    return total, deadline_us - total, 'overrun' if total > deadline_us else 'within'


def total_loss_floor(offered, drained_at_most, capacity, initial=0):
    if min(offered, drained_at_most, capacity, initial) < 0 or initial > capacity:
        raise ValueError('invalid queue bounds')
    return max(0, initial + offered - drained_at_most - capacity)


def burst(rate_per_second, service_per_second, ms, capacity, initial=0):
    counts = F(rate_per_second * ms, 1000), F(service_per_second * ms, 1000)
    return counts + (total_loss_floor(*counts, capacity, initial),)


def run():
    n = 0

    def check(label, actual, expected):
        nonlocal n
        if actual != expected:
            raise AssertionError((label, actual, expected))
        print(f'{label}: {actual}')
        n += 1

    source = tuple(Production(i, 'rx', b'abcdefghijkl')
                   for i in range(1, 7))
    ids = (1, 2, 3, 4, 5, 6)
    check('single owner baseline', shared_consumer(source, set()), (ids, ()))
    check('extra read-only consumer does not clone data', shared_consumer(source, {2, 4}),
          ((1, 3, 5, 6), (2, 4)))
    timing = {3: 1, 5: 1}
    observation = copied_observation(source, 2, timing)
    check('side observation leaves control sequence unchanged', observation.production, ids)
    check('diagnostic order: sourced, lost, delivered, pending',
          (observation.filtered, observation.dropped, tuple(m.identity for m in observation.delivered),
           tuple(m.identity for m in observation.pending)), ((), (3, 5), (1, 2), (4, 6)))
    mixed_trace = (source[0], replace(source[1], direction='tx-submission'))
    check('separate mixed mirror preserves direction, original size and prefix explicitly',
          copied_observation(mixed_trace, 2, {}, finalize=True).delivered[1],
          Mirror(2, 'tx-submission', 12, b'abcdefghij'))
    check('all eligible have a trace outcome', observation.conservation(), True)
    finished = copied_observation(source, 2, timing, finalize=True)
    check('draining cannot recover prior losses',
          (tuple(item.identity for item in finished.delivered), finished.pending, finished.dropped),
          ((1, 2, 4, 6), (), (3, 5)))
    busy = copied_observation(source, 2, {})
    check('stalled observer consumes none of production',
          (busy.production, busy.dropped, tuple(r.identity for r in busy.pending)), (ids, (3, 4, 5, 6), (1, 2)))
    filter_example = copied_observation(source, 2, timing, selected={2, 4, 6}, finalize=True)
    check('intentional filtering separate from ring loss',
          (filter_example.production, filter_example.filtered, filter_example.dropped,
           tuple(m.identity for m in filter_example.delivered)), (ids, (1, 3, 5), (), (2, 4, 6)))
    off = copied_observation(source, 2, {}, selected=set())
    check('policy samples none; not same as ring loss', (off.filtered, off.dropped), (ids, ()))
    no_room = copied_observation(source, 0, {})
    check('zero observation capacity does not block production',
          (no_room.production, no_room.dropped), (ids, ids))
    cost = mean_budget(10000, 120, 3, 10, 48)
    check('average overhead, one-core share and observer output bandwidth', cost, (150, F(3, 2000), 480000))
    check('local burst fails despite small average', control_window(98, 100, 20, cost[0]), (101, -1, 'overrun'))
    check('equality on local deadline', control_window(97, 100, 20, 150), (100, 0, 'within'))
    check('baseline alone was on time', control_window(98, 100, 0, 150), (98, 2, 'within'))
    check('20ms aggregate burst lower loss bound',
          burst(8000, 3000, 20, 64), (160, 60, 36))
    check('existing occupied slots reduce available headroom', total_loss_floor(160, 60, 64, 19), 55)
    check('aggregate lower bound zero is not a guarantee of none',
          total_loss_floor(6, 6, 2), 0)
    check('same six arrivals can still drop before hypothetical service begins',
          len(copied_observation(source, 2, {}, finalize=True).dropped), 4)

    for label, call in (
        ('negative clipping', lambda: copied_observation(source, 2, {}, clip=-1)),
        ('negative queue capacity', lambda: copied_observation(source, -1, {})),
        ('negative average event rate', lambda: mean_budget(-1, 120, 3, 10, 48)),
        ('initial queue outside capacity', lambda: total_loss_floor(6, 4, 2, 3)),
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
