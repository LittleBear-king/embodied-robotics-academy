from dataclasses import dataclass, replace
from itertools import product


@dataclass(frozen=True)
class Terms:
    version: str = 'IT020-synthetic-v1'
    bit_us: int = 10
    character_bits: int = 10
    request_chars: int = 2
    reply_chars: int = 3
    to_receive: int = 50
    first_limit: int = 300
    tail_limit: int = 400
    protection: int = 40
    back_to_send: int = 30
    backoff: int = 100
    preparation: int = 60
    finalization: int = 120
    retries: int = 2
    task_limit: int = 3500

    def __post_init__(self):
        if (min(self.bit_us, self.character_bits, self.request_chars, self.reply_chars) <= 0
                or min(self.to_receive, self.first_limit, self.tail_limit, self.protection,
                       self.back_to_send, self.backoff, self.preparation, self.finalization,
                       self.retries, self.task_limit) < 0):
            raise ValueError('invalid classroom term')

    @property
    def request(self):
        return self.bit_us * self.character_bits * self.request_chars

    @property
    def reply_wire(self):
        return self.bit_us * self.character_bits * self.reply_chars

    @property
    def fixed(self):
        return self.preparation + self.finalization

    @property
    def gap(self):
        return self.back_to_send + self.backoff

    @property
    def single_bound(self):
        return self.request + self.to_receive + self.first_limit + self.tail_limit + self.protection

    @property
    def max_attempts(self):
        return 1 + self.retries


@dataclass(frozen=True)
class Reply:
    first_after_ready: int | None
    duration: int | None = None
    same_attempt: bool = True
    separation_evidence: bool = True


@dataclass(frozen=True)
class Attempt:
    start: int
    send_end: int
    ready: int
    first_due: int
    matched_first: int | None
    tail_due: int | None
    decision: int
    protected_until: int
    reason: str


@dataclass(frozen=True)
class Result:
    status: str
    origin: int
    deadline: int
    settled_at: int
    attempts: tuple

    @property
    def slack(self):
        return self.deadline - self.settled_at


def reserve(config, count):
    if not 0 <= count <= config.max_attempts:
        raise ValueError('attempt count exceeds frozen contract')
    return config.fixed + count * config.single_bound + max(0, count - 1) * config.gap


def worst_fit(config):
    numerator = config.task_limit - config.fixed + config.gap
    return min(config.max_attempts, max(0, numerator // (config.single_bound + config.gap)))


def uncertain_remaining(now, deadline, need, *, comparable=True):
    if not comparable:
        return 'unknown_reference', None
    lo, hi = deadline[0] - now[1], deadline[1] - now[0]
    verdict = 'admissible' if lo >= need else 'insufficient' if hi < need else 'undetermined'
    return verdict, (lo, hi)


def model_attempt(config, start, witness):
    e = start + config.request
    ready = e + config.to_receive
    first_due = ready + config.first_limit
    delay = witness.first_after_ready
    full = witness.duration
    if delay is not None and delay < 0:
        raise ValueError('reply cannot precede the classroom receive window')
    if full is not None and (delay is None or full < config.reply_wire):
        raise ValueError('full reply contradicts classroom frame duration')
    first = tail_due = None
    if delay is None or not witness.same_attempt or delay > config.first_limit:
        at = first_due
        reason = 'no_first' if delay is None else 'foreign_first' if not witness.same_attempt else 'late_first'
    else:
        first = ready + delay
        tail_due = first + config.tail_limit
        if full is None or full > config.tail_limit:
            at = tail_due
            reason = 'no_complete' if full is None else 'late_complete'
        else:
            at = first + full
            reason = 'complete'
    return Attempt(start, e, ready, first_due, first, tail_due, at, at + config.protection, reason)


def replay(config, fixtures, origin=0):
    deadline = origin + config.task_limit
    if config.task_limit < config.fixed:
        return Result('infeasible_fixed_budget', origin, deadline, origin, ())
    now = origin + config.preparation
    attempts = []
    if deadline - now < config.single_bound + config.finalization:
        return Result('initial_attempt_not_budgeted', origin, deadline, now + config.finalization, ())
    status = 'scenario_missing_observation'
    for i in range(config.max_attempts):
        if i >= len(fixtures):
            break
        witness = fixtures[i]
        if i:
            now += config.gap
        edge = model_attempt(config, now, witness)
        attempts.append(edge)
        now = edge.protected_until
        if edge.reason == 'complete':
            status = 'success_seen'
            break
        if i + 1 == config.max_attempts:
            status = 'attempts_exhausted'
            break
        if not witness.separation_evidence:
            status = 'retry_isolation_unproved'
            break
        if deadline - now < config.gap + config.single_bound + config.finalization:
            status = 'retry_not_budgeted'
            break
    return Result(status, origin, deadline, now + config.finalization, tuple(attempts))


def run():
    cfg = Terms()
    absent = Reply(None)
    typical = Reply(120, 300)
    tail = Reply(300)
    edge_success = Reply(300, 400)
    n = 0

    def check(label, observed, expected):
        nonlocal n
        if observed != expected:
            raise AssertionError((label, observed, expected))
        print(f'{label}: {observed}')
        n += 1

    def summarise(item):
        return (item.status, item.settled_at - item.origin, item.slack,
                tuple(a.reason for a in item.attempts))

    print('frozen teaching terms:', cfg)
    check('8N1 request/response serialization', (cfg.request, cfg.reply_wire), (200, 300))
    check('three total attempts, exactly two links in the closed bound',
          (cfg.single_bound, cfg.gap, cfg.fixed, cfg.max_attempts, reserve(cfg, 3)), (990, 130, 180, 3, 3410))
    check('reservation by number of attempts', tuple(reserve(cfg, i) for i in range(4)), (180, 1170, 2290, 3410))
    check('standard time window admits all planned attempts statically', worst_fit(cfg), 3)
    check('shorter window cannot guarantee a third maximum over all branches',
          worst_fit(replace(cfg, task_limit=3400)), 2)
    check('too small for first maximum', worst_fit(replace(cfg, task_limit=1169)), 0)

    check('typical exact attempt timeline', model_attempt(cfg, 60, typical),
          Attempt(60, 260, 310, 610, 430, 830, 730, 770, 'complete'))
    check('one standard success', summarise(replay(cfg, (typical,))), ('success_seen', 890, 2610, ('complete',)))
    check('first timeout and no invented tail', model_attempt(cfg, 60, absent),
          Attempt(60, 260, 310, 610, None, None, 610, 650, 'no_first'))
    check('one first timeout then success', summarise(replay(cfg, (absent, typical))),
          ('success_seen', 1610, 1890, ('no_first', 'complete')))
    check('two first timeouts then success', summarise(replay(cfg, (absent, absent, typical))),
          ('success_seen', 2330, 1170, ('no_first', 'no_first', 'complete')))
    check('all first timeouts are not the maximum', summarise(replay(cfg, (absent,) * 3)),
          ('attempts_exhausted', 2210, 1290, ('no_first',) * 3))
    check('closed first and tail boundaries both accepted', model_attempt(cfg, 60, edge_success).reason, 'complete')
    check('first late by one tick', model_attempt(cfg, 60, Reply(301, 300)).reason, 'late_first')
    check('tail late by one tick', model_attempt(cfg, 60, Reply(300, 401)).reason, 'late_complete')
    check('previous attempt cannot supply matched first', model_attempt(cfg, 60, replace(typical, same_attempt=False)).reason, 'foreign_first')
    check('worst reachable success', summarise(replay(cfg, (tail, tail, edge_success))),
          ('success_seen', 3410, 90, ('no_complete', 'no_complete', 'complete')))
    check('same elapsed but failure', summarise(replay(cfg, (tail,) * 3)),
          ('attempts_exhausted', 3410, 90, ('no_complete',) * 3))
    check('separate observation of the return-and-backoff gap', replay(cfg, (absent, typical)).attempts[1].start, 780)

    check('time remaining cannot prove isolation',
          summarise(replay(cfg, (replace(absent, separation_evidence=False), typical))),
          ('retry_isolation_unproved', 770, 2730, ('no_first',)))
    check('first maximal timeout consumed retry headroom',
          summarise(replay(replace(cfg, task_limit=2200), (tail, typical))),
          ('retry_not_budgeted', 1170, 1030, ('no_complete',)))
    check('exact retry admission and settlement at its deadline',
          summarise(replay(replace(cfg, task_limit=2290), (tail, tail, typical))),
          ('retry_not_budgeted', 2290, 0, ('no_complete', 'no_complete')))
    check('static maximum and actual prefix-based admission differ',
          replay(replace(cfg, task_limit=3400), (absent, absent, typical)).status, 'success_seen')
    check('cannot reserve conservative first attempt though typical might fit',
          summarise(replay(replace(cfg, task_limit=1169), (typical,))),
          ('initial_attempt_not_budgeted', 180, 989, ()))
    check('root configuration infeasible before any communication plan',
          summarise(replay(replace(cfg, task_limit=179), (typical,))),
          ('infeasible_fixed_budget', 0, 179, ()))
    shifted = replay(cfg, (absent, typical), origin=1000)
    check('absolute deadline belongs to original task', (shifted.deadline, shifted.settled_at, shifted.slack), (4500, 2610, 1890))
    check('remaining bound straddles conservative admission',
          uncertain_remaining((2258, 2262), (3498, 3502), 1240), ('undetermined', (1236, 1244)))
    check('the exact boundary is sufficient', uncertain_remaining((2260, 2260), (3500, 3500), 1240),
          ('admissible', (1240, 1240)))
    check('no provenance means no subtraction', uncertain_remaining((2260, 2260), (3500, 3500), 1240, comparable=False),
          ('unknown_reference', None))
    check('10 extra per attempt affects the bound three times',
          reserve(replace(cfg, to_receive=60), 3), 3440)
    check('10 extra per link affects the bound twice',
          reserve(replace(cfg, backoff=110), 3), 3430)
    check('10 extra fixed is charged only once',
          reserve(replace(cfg, finalization=130), 3), 3420)

    combinations = 0
    for limit in (179, 180, 1169, 1170, 2290, 3400, 3500):
        cap = replace(cfg, task_limit=limit)
        for planned in product((absent, typical, tail, edge_success), repeat=3):
            result = replay(cap, planned)
            attempts = result.attempts
            if not (result.slack >= 0 and len(attempts) <= cap.max_attempts):
                raise AssertionError((limit, planned, result))
            if attempts:
                spent = cap.fixed + sum(a.protected_until - a.start for a in attempts) + (len(attempts) - 1) * cap.gap
                if result.settled_at != result.origin + spent or spent > reserve(cap, len(attempts)):
                    raise AssertionError((limit, planned, result, spent))
            combinations += 1
    check('controlled product of bounded scenarios across seven deadlines', combinations, 448)
    print(f'PASS: {n} named checks, including {combinations} deterministic scenario combinations')


if __name__ == '__main__':
    run()
