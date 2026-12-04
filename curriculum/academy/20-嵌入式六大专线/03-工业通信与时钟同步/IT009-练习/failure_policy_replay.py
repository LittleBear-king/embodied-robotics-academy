from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Reading:
    seq: int
    captured: tuple | None
    pressure_kpa: int = 80
    scope: str = 'station-A/run-1'
    valid: bool = True


@dataclass(frozen=True)
class Alternative:
    captured: tuple
    independent: bool = True
    category: str = 'activity_observed'


@dataclass(frozen=True)
class Result:
    strict: str
    monitor: str
    diagnostic: str
    reason: str
    historic: tuple | None = None
    alternative: str | None = None


def age(now, captured):
    if captured is None:
        return None
    lo, hi = captured
    if lo > hi or hi > now:
        return 'time_conflict'
    return now - hi, now - lo


def within(bounds, cap):
    return isinstance(bounds, tuple) and bounds[1] <= cap


class Policy:
    def __init__(self):
        # Each scenario begins in a prequalified steady run; the first
        # healthy observation seeds its history, not a cold-start admission.
        self.expected_scope = 'station-A/run-1'
        self.history = None
        self.failed_at = None
        self.candidate = None
        self.watermark = None
        self.previous_now = None

    def step(self, now, reading=None, alternative=None, *, revoke=False, scope=None):
        if self.previous_now is not None and now < self.previous_now:
            raise ValueError('evaluation reference went backwards')
        self.previous_now = now

        if revoke:
            self.history = None
            reason = 'history_revoked'
        elif scope is not None and scope != self.expected_scope:
            self.history = self.watermark = None
            self.expected_scope = scope
            reason = 'scope_changed'
        elif reading is None:
            reason = 'missing'
        elif reading.scope != self.expected_scope:
            reason = 'wrong_identity'
        elif not reading.valid:
            reason = 'malformed'
        else:
            bounds = age(now, reading.captured)
            if bounds is None:
                reason = 'unknown_age'
            elif bounds == 'time_conflict':
                reason = bounds
            elif bounds[0] > 30:
                reason = 'stale'
            elif bounds[1] > 30:
                reason = 'age_uncertain'
            elif self.watermark is not None and (
                    reading.seq <= self.watermark.seq or
                    reading.captured[0] <= self.watermark.captured[1]):
                reason = 'not_new'
            else:
                reason = None

        if reason is None:
            self.watermark = reading
            if self.failed_at is None or (
                    self.candidate is not None and now - self.candidate <= 20):
                self.candidate = self.failed_at = None
                self.history = reading
                return Result('current', 'current', 'current', 'qualified')
            self.candidate = now
            reason = 'awaiting_recovery'
        else:
            self.candidate = None
            if self.failed_at is None:
                self.failed_at = now

        # Keep the original stable sample and its actual bounded age.
        holding = self.history is not None and within(age(now, self.history.captured), 60)
        historic = ((self.history.seq, self.history.pressure_kpa, self.history.captured,
                     age(now, self.history.captured)) if holding else None)

        allowed = {'missing', 'stale', 'unknown_age', 'age_uncertain', 'awaiting_recovery'}
        degrade = (reason in allowed and alternative is not None and alternative.independent
                   and within(age(now, alternative.captured), 12) and now - self.failed_at <= 45)
        return Result('rejected', 'marked_history' if holding else 'unavailable',
                      'degraded_category' if degrade else 'unavailable', reason,
                      historic, alternative.category if degrade else None)


def point(t):
    return t, t


def run():
    n = 0

    def check(label, actual, expected):
        nonlocal n
        if actual != expected:
            raise AssertionError((label, actual, expected))
        n += 1

    def labels(result):
        return result.strict, result.monitor, result.diagnostic, result.reason

    current = 'current', 'current', 'current', 'qualified'
    stable = Reading(1, point(90))

    def fresh(t):
        return Alternative(point(t - 1))

    def seeded(reading=stable):
        policy = Policy()
        check('healthy seed', labels(policy.step(100, reading)), current)
        return policy

    replay = seeded()
    b = Reading(2, point(169))
    rows = [
        (121, stable, ('rejected', 'marked_history', 'degraded_category', 'stale')),
        (145, None, ('rejected', 'marked_history', 'degraded_category', 'missing')),
        (150, None, ('rejected', 'marked_history', 'degraded_category', 'missing')),
        (151, None, ('rejected', 'unavailable', 'degraded_category', 'missing')),
        (166, None, ('rejected', 'unavailable', 'degraded_category', 'missing')),
        (167, None, ('rejected', 'unavailable', 'unavailable', 'missing')),
        (170, b, ('rejected', 'unavailable', 'unavailable', 'awaiting_recovery')),
        (171, b, ('rejected', 'unavailable', 'unavailable', 'not_new')),
        (175, Reading(3, point(174)), ('rejected', 'unavailable', 'unavailable', 'awaiting_recovery')),
        (178, Reading(4, point(177)), current),
    ]
    print('now | strict | monitor | diagnostics | reason')
    for now, data, expected in rows:
        result = replay.step(now, data, fresh(now))
        check(f'timeline {now}', labels(result), expected)
        print(' | '.join(map(str, (now, *labels(result)))))
        if now == 150:
            check('historic mark retained at inclusive bound', result.historic, (1, 80, point(90), (60, 60)))
    check('successful second candidate promoted', replay.history.seq, 4)
    check('completed failure interval closed', replay.failed_at, None)
    check('another outage starts a new independent budget',
          replay.step(180, None, fresh(180)).diagnostic, 'degraded_category')
    check('new episode origin', replay.failed_at, 180)

    policy = seeded()
    check('bounded alternative at maximum own age',
          policy.step(121, None, Alternative(point(109))).diagnostic, 'degraded_category')
    check('alternative too old despite open episode budget',
          policy.step(122, None, Alternative(point(109))).diagnostic, 'unavailable')
    check('same cause cannot qualify as independent',
          policy.step(123, None, Alternative(point(122), independent=False)).diagnostic, 'unavailable')
    check('alternative uncertainty straddles its limit',
          policy.step(124, None, Alternative((111, 113))).diagnostic, 'unavailable')
    check('change cause to missing does not reset budget', policy.failed_at, 121)

    policy = seeded()
    check('old history independent of malformed current input',
          labels(policy.step(121, replace(stable, valid=False), fresh(121))),
          ('rejected', 'marked_history', 'unavailable', 'malformed'))
    check('explicit revocation clears old history',
          labels(policy.step(122, None, fresh(122), revoke=True)),
          ('rejected', 'unavailable', 'unavailable', 'history_revoked'))

    policy = seeded()
    check('external scope change clears old display',
          labels(policy.step(121, None, fresh(121), scope='station-B/run-1')),
          ('rejected', 'unavailable', 'unavailable', 'scope_changed'))
    check('original source no longer accepted',
          policy.step(122, stable, fresh(122)).reason, 'wrong_identity')

    policy = seeded()
    check('unknown primary time not rewritten as stale',
          labels(policy.step(121, Reading(2, None), fresh(121))),
          ('rejected', 'marked_history', 'degraded_category', 'unknown_age'))
    check('uncertain primary time class retained',
          policy.step(122, Reading(2, (91, 93)), fresh(122)).reason, 'age_uncertain')

    threshold = seeded()
    check('primary equality accepted in normal mode', labels(threshold.step(122, Reading(2, (92, 93)))), current)

    uncertain_hold = seeded(Reading(1, (90, 92)))
    check('history upper endpoint equals limit',
          uncertain_hold.step(150, None).historic, (1, 80, (90, 92), (58, 60)))
    check('history upper endpoint past limit',
          uncertain_hold.step(151, None).historic, None)

    for delta in (20, 21):
        policy = seeded()
        policy.step(121)
        check('first qualified candidate does not alter displayed anchor',
              policy.step(125, Reading(2, (121, 123))).historic[0], 1)
        received = policy.step(125 + delta, Reading(3, point(124 + delta)))
        check(f'recovery inclusive window {delta}', received.reason, 'qualified' if delta == 20 else 'awaiting_recovery')

    reset = seeded()
    reset.step(121)
    reset.step(124, Reading(2, point(122)))
    check('invalid step breaks sequence', reset.step(125, Reading(3, None)).reason, 'unknown_age')
    check('replayed former candidate still not new', reset.step(126, Reading(2, point(122))).reason, 'not_new')
    check('new observation only starts new continuity',
          reset.step(127, Reading(4, point(126))).reason, 'awaiting_recovery')
    check('time ranges must provide strict separation',
          reset.step(128, Reading(5, (125, 127))).reason, 'not_new')

    print(f'PASS: {n} deterministic checks')


if __name__ == '__main__':
    run()
