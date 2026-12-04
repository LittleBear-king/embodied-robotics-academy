from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Config:
    version: str = 'IT014-synthetic-v1'
    timebase: str = 'fixture-clock/run-1 (us)'
    order: tuple = ('A', 'B', 'C')
    bit_us: int = 10
    data: int = 8
    parity: int = 0
    stop: int = 1
    request_chars: int = 2
    reply_chars: int = 3
    turnaround: int = 50
    first_limit: int = 800
    tail_limit: int = 400
    guard: int = 100
    period: int = 3000
    grid: int = 0

    def __post_init__(self):
        if (min(self.data, self.stop, self.bit_us, self.request_chars, self.reply_chars, self.period) <= 0
                or min(self.parity, self.turnaround, self.first_limit, self.tail_limit, self.guard) < 0
                or not self.order or len(self.order) != len(set(self.order))):
            raise ValueError('invalid frozen classroom configuration')

    @property
    def character(self):
        return (1 + self.data + self.parity + self.stop) * self.bit_us


@dataclass(frozen=True)
class Response:
    first_after_ready: int | None
    full_duration: int | None = None
    isolated: bool = True
    right_transaction: bool = True


@dataclass(frozen=True)
class Slot:
    node: str
    start: int
    request_end: int
    ready: int
    first_deadline: int
    qualified_first: int | None
    tail_deadline: int | None
    exit: int
    guarded_end: int
    status: str
    observation: str
    isolated: bool


@dataclass(frozen=True)
class Round:
    slots: tuple
    planned_deadline: int
    end: int
    headroom: int
    status: str
    next_grid: int
    skipped: int
    isolation_proven: bool


def do_slot(cfg, name, start, response):
    request_end = start + cfg.request_chars * cfg.character
    ready = request_end + cfg.turnaround
    first_deadline = ready + cfg.first_limit
    tail_deadline = qualified_first = None
    first = response.first_after_ready
    if first is not None and first < 0:
        raise ValueError('negative time from reception readiness')
    if response.full_duration is not None and response.full_duration < cfg.reply_chars * cfg.character:
        raise ValueError('a full reply cannot be shorter than the classroom bit budget')
    if first is None and response.full_duration is not None:
        raise ValueError('no first boundary for the claimed full reply')
    if first is None or not response.right_transaction or first > cfg.first_limit:
        end, status = first_deadline, 'first_timeout'
        observation = ('absent' if first is None else 'wrong_transaction'
                       if not response.right_transaction else 'late_first')
    else:
        qualified_first = ready + first
        tail_deadline = qualified_first + cfg.tail_limit
        tail = response.full_duration
        if tail is None or tail > cfg.tail_limit:
            end, status = tail_deadline, 'tail_timeout'
            observation = 'partial' if tail is None else 'late_tail'
        else:
            end, status, observation = qualified_first + tail, 'complete', 'timely'
    return Slot(name, start, request_end, ready, first_deadline, qualified_first, tail_deadline, end,
                end + cfg.guard, status, observation, response.isolated)


def replay(cfg, responses, initial=0):
    if (initial - cfg.grid) % cfg.period or initial < cfg.grid:
        raise ValueError('initial point must be on the frozen grid')
    if set(cfg.order) != set(responses):
        raise ValueError('responses must be declared for every configured node')
    slots = []
    now = initial
    for name in cfg.order:
        slot = do_slot(cfg, name, now, responses[name])
        slots.append(slot)
        now = slot.guarded_end

    used = now - initial
    periods = max(1, (used + cfg.period - 1) // cfg.period)
    deadline = initial + cfg.period
    return Round(tuple(slots), deadline, now, deadline - now,
                 'overrun' if now > deadline else 'on_time',
                 initial + periods * cfg.period, periods - 1, all(s.isolated for s in slots))


def run():
    count = 0
    cfg = Config()
    baseline = {'A': Response(100, 300), 'B': Response(150, 300), 'C': Response(250, 300)}
    print('frozen baseline:', cfg)
    print('contract: inclusive first/tail/deadline; protection after each slot; '
          'continue candidate accounting; do not claim isolation without independent evidence; '
          'skip occupied starts on the original grid')

    def verify(tag, actual, expected):
        nonlocal count
        if actual != expected:
            raise AssertionError((tag, actual, expected))
        print(f'{tag}: {actual}')
        count += 1

    def altered(**updates):
        return dict(baseline, **updates)

    def summary(r):
        return (r.end, r.headroom, r.status, r.next_grid, r.skipped, r.isolation_proven,
                tuple(s.status for s in r.slots))

    complete = ('complete',) * 3
    normal = replay(cfg, baseline)
    verify('exact normal end, slack, grid and result', summary(normal), (2450, 550, 'on_time', 3000, 0, True, complete))
    for actual, expected in zip(normal.slots, (
        Slot('A', 0, 200, 250, 1050, 350, 750, 650, 750, 'complete', 'timely', True),
        Slot('B', 750, 950, 1000, 1800, 1150, 1550, 1450, 1550, 'complete', 'timely', True),
        Slot('C', 1550, 1750, 1800, 2600, 2050, 2450, 2350, 2450, 'complete', 'timely', True),
    )):
        verify('normal slot ' + actual.node, actual, expected)

    none = Response(None)
    one = replay(cfg, altered(C=none))
    verify('single timeout does not overrun', summary(one),
           (2700, 300, 'on_time', 3000, 0, True, ('complete', 'complete', 'first_timeout')))
    verify('no first, no tail timer', (one.slots[2].qualified_first, one.slots[2].tail_deadline), (None, None))
    two = replay(cfg, altered(A=none, B=none))
    verify('two first timeouts overrun', summary(two),
           (3200, -200, 'overrun', 6000, 1, True, ('first_timeout', 'first_timeout', 'complete')))
    slow = replay(cfg, altered(B=Response(750, 300)))
    verify('slow but successful response overruns', summary(slow), (3050, -50, 'overrun', 6000, 1, True, complete))
    verify('C starts 600 later, not 600 slower',
           (slow.slots[2].start - normal.slots[2].start, slow.end - slow.slots[2].start), (600, 900))
    exact = replay(cfg, altered(B=Response(700, 300)))
    verify('exact round boundary and no skip', summary(exact), (3000, 0, 'on_time', 3000, 0, True, complete))
    verify('one microsecond beyond round limit', replay(cfg, altered(B=Response(701, 300))).headroom, -1)
    partial = replay(cfg, altered(B=Response(150)))
    verify('tail timeout distinct from first', summary(partial),
           (2550, 450, 'on_time', 3000, 0, True, ('complete', 'tail_timeout', 'complete')))
    verify('tail deadline starts when first actually seen',
           (partial.slots[1].qualified_first, partial.slots[1].exit), (1150, 1550))
    verify('same tail-inclusive duration can be complete',
           summary(replay(cfg, altered(B=Response(150, 400)))), (2550, 450, 'on_time', 3000, 0, True, complete))
    longest = replay(cfg, {name: Response(800, 400) for name in cfg.order})
    verify('three individually permitted replies cannot guarantee a round',
           summary(longest), (4650, -1650, 'overrun', 6000, 1, True, complete))
    late_head = replay(cfg, altered(C=Response(801, 300, isolated=False)))
    verify('late head remains a timeout; hypothetical time fit not isolation',
           summary(late_head), (2700, 300, 'on_time', 3000, 0, False, ('complete', 'complete', 'first_timeout')))
    verify('late candidate observation retained separately', late_head.slots[2].observation, 'late_first')
    verify('late tail after timely first', replay(cfg, altered(B=Response(150, 401))).slots[1].observation, 'late_tail')
    verify('wrong transaction does not restart timer',
           replay(cfg, altered(B=Response(1, 300, right_transaction=False))).slots[1].status, 'first_timeout')
    shifted = replay(cfg, altered(A=none, B=none), initial=3000)
    verify('absolute schedule preserves the original grid', (shifted.planned_deadline, shifted.end, shifted.next_grid), (6000, 6200, 9000))
    short = replace(cfg, period=1000)
    verify('can count multiple occupied grid positions', replay(short, baseline).skipped, 2)
    verify('every neighbor starts after its predecessor guard',
           all(a.guarded_end == b.start for a, b in zip(two.slots, two.slots[1:])), True)
    verify('last protection is part of the round', normal.end - normal.slots[-1].exit, 100)
    verify('guard 10 wider adds three times, not two', replay(replace(cfg, guard=110), baseline).end, 2480)
    verify('extending first limit leaves normal time', replay(replace(cfg, first_limit=1000), baseline).end, 2450)
    verify('extending first limit adds missing-wait time', replay(replace(cfg, first_limit=1000), altered(C=none)).end, 2900)
    verify('extending period changes deadline, not expense',
           replay(replace(cfg, period=3300), baseline).headroom, 850)

    for name, call in (
        ('negative guard', lambda: replace(cfg, guard=-1)),
        ('invalid grid', lambda: replay(cfg, baseline, initial=1)),
        ('undeclared node', lambda: replay(cfg, {'A': baseline['A']})),
        ('impossible short full reply', lambda: replay(cfg, altered(A=Response(100, 299)))),
        ('no first but supposed complete', lambda: replay(cfg, altered(A=Response(None, 300)))),
    ):
        try:
            call()
        except ValueError:
            verify(name, 'rejected configuration/input', 'rejected configuration/input')
        else:
            raise AssertionError(name)
    print(f'PASS: {count} deterministic checks')


if __name__ == '__main__':
    run()
