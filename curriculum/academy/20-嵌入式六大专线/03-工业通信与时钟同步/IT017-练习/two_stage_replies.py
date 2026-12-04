from dataclasses import dataclass, replace

IDENTITY = ('desk-A/session-1', 'card-17', 'summary-station', 'attempt-1')
CLOCK = 'fixture-reference/epoch-1'
ISSUED = 100
SOURCES = {'receipt': 'complete-ingress', 'completion': 'summary-commit'}


@dataclass(frozen=True)
class Report:
    stage: str
    event_id: str
    happened: int
    seen: int
    source: str
    identity: tuple = IDENTITY
    clock: str = CLOCK


@dataclass(frozen=True)
class Phase:
    evidence: str
    occurred_elapsed: int | None = None
    observed_elapsed: int | None = None
    occurred_status: str = 'unknown'
    observed_status: str = 'unknown'
    occurred_due: int | None = None
    observed_due: int | None = None


@dataclass(frozen=True)
class Conclusion:
    overall: str
    receipt: Phase
    completion: Phase
    notes: tuple


def phase(witness, origin, event_budget, observe_budget, evaluation):
    if origin is None:
        return Phase('seen_without_receipt_anchor' if witness else 'unknown_without_receipt_anchor')
    event_due = origin + event_budget
    observe_due = origin + observe_budget
    if witness is None:
        state = 'unknown_after_observation_window' if evaluation > observe_due else 'unknown_in_observation_window'
        return Phase(state, occurred_due=event_due, observed_due=observe_due)
    return Phase('established', witness.happened - origin, witness.seen - origin,
                 'timely' if witness.happened <= event_due else 'late',
                 'timely' if witness.seen <= observe_due else 'late', event_due, observe_due)


def assess(reports, evaluation):
    if evaluation < ISSUED:
        raise ValueError('evaluation predates fixed outbound event')
    candidates = {stage: [] for stage in SOURCES}
    notes = set()
    conflicts = set()
    for item in reports:
        if item.clock != CLOCK:
            notes.add('incomparable_clock')
            continue
        if item.seen > evaluation:
            continue
        if item.identity != IDENTITY:
            notes.add('wrong_identity')
            continue
        if item.stage not in SOURCES or SOURCES[item.stage] != item.source:
            notes.add('wrong_stage_source')
            continue
        if item.happened > item.seen or item.happened < ISSUED:
            conflicts.add('inadmissible_event_order')
            continue
        candidates[item.stage].append(item)

    first = {}
    for stage, options in candidates.items():
        if len({(r.event_id, r.happened) for r in options}) > 1:
            conflicts.add(stage + '_disagreement')
            first[stage] = None
            continue
        first[stage] = min(options, key=lambda r: r.seen, default=None)
    receipt = first['receipt']
    completion = first['completion']
    if receipt and completion and completion.happened < receipt.happened:
        conflicts.add('completion_before_receipt')
        completion = None

    ingress = phase(receipt, ISSUED, 20, 25, evaluation)
    work = phase(completion, receipt.happened if receipt else None, 60, 70, evaluation)
    flags = (ingress.occurred_status, ingress.observed_status, work.occurred_status, work.observed_status)
    overall = ('conflict' if conflicts else 'deadline_violated' if 'late' in flags
               else 'both_timely' if all(s == 'timely' for s in flags) else 'unknown')
    return Conclusion(overall, ingress, work, tuple(sorted(notes | conflicts)))


def run():
    count = 0

    def check(label, observed, expected):
        nonlocal count
        if observed != expected:
            raise AssertionError((label, observed, expected))
        print(f'{label}: {observed}')
        count += 1

    r = Report('receipt', 'r1', 112, 116, 'complete-ingress')
    c = Report('completion', 'c1', 165, 171, 'summary-commit')

    def lookup(rs, evaluation=200):
        result = assess(rs, evaluation)
        return (result.overall, (result.receipt.occurred_status, result.receipt.observed_status),
                (result.completion.occurred_status, result.completion.observed_status))

    gold = assess((r, c), 200)
    check('normal: fixed separate durations and deadlines', gold,
          Conclusion('both_timely', Phase('established', 12, 16, 'timely', 'timely', 120, 125),
                     Phase('established', 53, 59, 'timely', 'timely', 172, 182), ()))

    timely = ('timely', 'timely')
    unknown = ('unknown', 'unknown')
    check('receipt is not completion', lookup((r,)), ('unknown', timely, unknown))
    check('no arrival by first observation deadline is unknown',
          assess((), 126).receipt.evidence, 'unknown_after_observation_window')
    check('exact deadline not yet exceeded', assess((), 125).receipt.evidence, 'unknown_in_observation_window')
    check('missing work at evaluation after its deadline', assess((r,), 200).completion.evidence,
          'unknown_after_observation_window')
    check('work event timely, late delivery confirmed', lookup((r, replace(c, seen=183))),
          ('deadline_violated', timely, ('timely', 'late')))
    check('late work event, delivery still inside its separate window',
          lookup((r, replace(c, happened=173, seen=179))), ('deadline_violated', timely, ('late', 'timely')))
    check('receipt event late despite timely feedback', lookup((replace(r, happened=121, seen=125), replace(c, happened=175, seen=179))),
          ('deadline_violated', ('late', 'timely'), timely))
    check('receipt event timely, receipt report late', lookup((replace(r, happened=120, seen=126), replace(c, happened=177, seen=185))),
          ('deadline_violated', ('timely', 'late'), timely))
    check('all four closed boundaries accepted', lookup((replace(r, happened=120, seen=125), replace(c, happened=180, seen=190))),
          ('both_timely', timely, timely))
    check('same-tick ingress and application completion',
          lookup((r, replace(c, happened=112, seen=113))), ('both_timely', timely, timely))
    check('absolute work timing anchored to occurrence not receipt visibility',
          lookup((replace(r, seen=125), replace(c, happened=173, seen=179))), ('deadline_violated', timely, ('late', 'timely')))

    reordered = (replace(c, happened=118, seen=119), replace(r, seen=124))
    early = assess(reordered, 120)
    check('completion report seen before its receipt anchor', early.completion.evidence, 'seen_without_receipt_anchor')
    check('do not impute a work deadline from receipt not yet visible', early.completion.observed_due, None)
    check('chronological occurrence remains valid with reordered observations',
          lookup(reordered, 124), ('both_timely', timely, timely))
    check('evaluation consumes only already visible observation',
          lookup((r, c), 170), ('unknown', timely, unknown))

    for label, key in (
        ('other attempt', (*IDENTITY[:-1], 'attempt-2')),
        ('other sender epoch', ('desk-A/session-2', *IDENTITY[1:])),
        ('other target', (*IDENTITY[:2], 'another-station', IDENTITY[3])),
    ):
        foreign = assess((r, replace(c, identity=key)), 200)
        check(label + ' does not close our application stage',
              (foreign.overall, foreign.receipt.evidence, foreign.completion.evidence, foreign.notes),
              ('unknown', 'established', 'unknown_after_observation_window', ('wrong_identity',)))
    check('upstream source cannot assert commit', assess((r, replace(c, source='enqueue')), 200).notes, ('wrong_stage_source',))
    check('clock reference after reset is not raw comparable', assess((r, replace(c, clock='fixture-reference/epoch-2')), 200).notes,
          ('incomparable_clock',))

    check('late identical duplicate cannot replace earliest valid evidence',
          assess((replace(r, seen=150), c, r, replace(c, seen=192)), 200), gold)
    check('earliest visible when late duplicate actually the first', lookup((replace(r, seen=150), c)), ('deadline_violated', ('timely', 'late'), timely))
    check('repeated receipt never implies work report', lookup((r, replace(r, seen=150))), ('unknown', timely, unknown))
    same_stage_conflict = assess((r, replace(r, happened=113, seen=117), c), 200)
    check('same claimed stage event different source time conflicts',
          (same_stage_conflict.overall, same_stage_conflict.notes), ('conflict', ('receipt_disagreement',)))
    check('different event identity for unique committed phase', assess((r, c, replace(c, event_id='c2')), 200).notes,
          ('completion_disagreement',))
    reversed_event = assess((r, replace(c, happened=111, seen=130)), 200)
    check('impossible actual event order remains conflict',
          (reversed_event.overall, reversed_event.notes), ('conflict', ('completion_before_receipt',)))
    check('report cannot be seen before its own event', assess((r, replace(c, seen=164)), 200).notes, ('inadmissible_event_order',))
    check('confirmed late first stage visible even if later evidence unknown',
          lookup((replace(r, happened=121, seen=125),)), ('deadline_violated', ('late', 'timely'), unknown))
    print(f'PASS: {count} deterministic checks')


if __name__ == '__main__':
    run()
