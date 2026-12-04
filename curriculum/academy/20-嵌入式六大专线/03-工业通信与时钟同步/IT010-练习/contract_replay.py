from dataclasses import dataclass, replace
from itertools import combinations

REFERENCE = 'reference/run-1'
REQUEST = ('desk-A/run-1', 7, 'sample-bench-A')


@dataclass(frozen=True)
class Stamp:
    lo: int
    hi: int
    reference: str | None = REFERENCE

    def __post_init__(self):
        if self.lo > self.hi:
            raise ValueError('reversed stamp interval')


@dataclass(frozen=True)
class Event:
    at: Stamp
    key: tuple = REQUEST


@dataclass(frozen=True)
class Choice:
    event: Event
    token: str
    ended: Stamp | None = None


@dataclass(frozen=True)
class Feedback:
    sampled: Stamp
    observed: Stamp
    sample_key: tuple
    value: int
    observation_id: str
    key: tuple = REQUEST
    choice_token: str = 'picked-A'
    unit: str = 'mm'
    observer: str = 'designated-observer'
    source: str = 'measurement'


@dataclass(frozen=True)
class Case:
    sent: Event | None = None
    received: Event | None = None
    response: Event | None = None
    selected: Choice | None = None
    rejected: Event | None = None
    feedback: tuple = ()


@dataclass(frozen=True)
class Verdict:
    state: str
    stage: str
    response_seen: bool
    reasons: tuple


def comparable(a, b):
    return a.reference is not None and a.reference == b.reference


def before(a, b, *, strictly=False):
    return comparable(a, b) and (a.hi < b.lo if strictly else a.hi <= b.lo)


def visible(event, cutoff):
    return event is not None and event.key == REQUEST and before(event.at, cutoff)


def measure_reason(data, selection, sent, cutoff):
    if data.key != REQUEST or data.choice_token != selection.token:
        return 'wrong_feedback_binding'
    if data.observer != 'designated-observer':
        return 'wrong_observer'
    if data.source != 'measurement' or data.sample_key[0] != 'synthetic-gauge':
        return 'not_independent_measurement'
    if data.unit != 'mm' or type(data.value) is not int:
        return 'wrong_unit_or_encoding'
    if not comparable(data.sampled, sent) or not comparable(data.observed, sent):
        return 'reference_unknown'
    if not before(selection.event.at, data.sampled, strictly=True):
        return 'sampling_not_proven_after_adoption'
    if selection.ended is not None and not before(data.sampled, selection.ended, strictly=True):
        return 'outside_adoption_epoch'
    if not before(data.sampled, data.observed):
        return 'observation_order_not_proven'
    if not before(data.observed, cutoff):
        return 'observation_not_yet_proven'
    if data.observed.hi > sent.lo + 60:
        return 'observation_deadline'
    if data.observed.hi - data.sampled.lo > 12:
        return 'feedback_too_old'
    if not 98 <= data.value <= 102:
        return 'position_outside'
    return None


def explain(case, cutoff):
    if not visible(case.sent, cutoff):
        return Verdict('unknown', 'none', False, ('outbound_unproven',))
    sent = case.sent.at
    if not visible(case.received, cutoff) or not before(sent, case.received.at):
        return Verdict('unknown', 'issued', False, ('receipt_unproven',))
    received = case.received.at
    response = visible(case.response, cutoff) and before(received, case.response.at)
    selected = (case.selected is not None and visible(case.selected.event, cutoff)
                and before(received, case.selected.event.at))
    rejected = visible(case.rejected, cutoff) and before(received, case.rejected.at)
    if rejected and selected:
        return Verdict('unknown', 'received', response, ('conflicting_stage_evidence',))
    if rejected:
        return Verdict('rejected', 'received', response, ('explicit_rejection',))
    if not selected:
        return Verdict('unknown', 'received', response, ('adoption_unproven',))

    valid = []
    failures = set()
    for item in case.feedback:
        error = measure_reason(item, case.selected, sent, cutoff)
        if error is None:
            valid.append(item)
        else:
            failures.add(error)
    for first, second in combinations(valid, 2):
        ordered = (before(first.sampled, second.sampled, strictly=True)
                   or before(second.sampled, first.sampled, strictly=True))
        if first.sample_key != second.sample_key and ordered:
            return Verdict('complete', 'adopted', response, ())
    failures.add('two_distinct_ordered_samples_unproven')
    failures.add('window_elapsed' if cutoff.lo > sent.hi + 60 else 'window_not_proven_elapsed')
    return Verdict('unknown', 'adopted', response, tuple(sorted(failures)))


def t(point):
    return Stamp(point, point)


def run():
    sent, received, response, chosen = map(lambda n: Event(t(n)), (100, 105, 106, 110))
    selection = Choice(chosen, 'picked-A')
    first = Feedback(t(118), t(121), ('synthetic-gauge', 'epoch-A', 5), 98, 'observe-01')
    second = Feedback(t(126), t(130), ('synthetic-gauge', 'epoch-A', 6), 102, 'observe-02')
    golden = Case(sent, received, response, selection, feedback=(first, second))
    late_enough = t(200)
    count = 0

    def check(label, scenario, expected, *, by=late_enough, reason=None):
        nonlocal count
        got = explain(scenario, by)
        if (got.state, got.stage, got.response_seen) != expected or (reason and reason not in got.reasons):
            raise AssertionError((label, got, expected, reason))
        print(label, got)
        count += 1

    accepted = 'complete', 'adopted', True
    pending = 'unknown', 'adopted', True
    check('golden, both closed position edges', golden, accepted)
    check('issued only', Case(sent), ('unknown', 'issued', False), reason='receipt_unproven')
    check('receipt and response only', Case(sent, received, response), ('unknown', 'received', True), reason='adoption_unproven')
    check('adoption without measurement', replace(golden, feedback=()), pending, reason='two_distinct_ordered_samples_unproven')
    check('response unnecessary for proof', replace(golden, response=None), ('complete', 'adopted', False))
    check('feedback list order irrelevant', replace(golden, feedback=(second, first)), accepted)
    check('wrong request generation on receipt', replace(golden, received=replace(received, key=('desk-A/run-2', 7, 'sample-bench-A'))),
          ('unknown', 'issued', False))
    check('future feedback not already observed', golden, pending, by=t(125), reason='observation_not_yet_proven')
    check('actual cutoff not yet elapsed', golden, pending, by=t(125), reason='window_not_proven_elapsed')
    check('explicit preselection refusal', replace(golden, selected=None, rejected=Event(t(108))), ('rejected', 'received', True))
    check('reject and adoption conflict', replace(golden, rejected=Event(t(108))), ('unknown', 'received', True), reason='conflicting_stage_evidence')
    check('refusal with missing ingress is not proof', replace(golden, received=None, rejected=Event(t(108))), ('unknown', 'issued', False))

    def swap(item):
        return replace(golden, feedback=(first, item))

    check('command echo is not measurement', swap(replace(second, source='echo')), pending, reason='not_independent_measurement')
    duplicate = replace(first, observed=t(122), observation_id='observe-another')
    check('two reports of same sample', swap(duplicate), pending, reason='two_distinct_ordered_samples_unproven')
    check('same value in different samples valid', swap(replace(second, value=98)), accepted)
    check('wrong adoption binding', swap(replace(second, choice_token='picked-other')), pending, reason='wrong_feedback_binding')
    check('wrong independent observer', swap(replace(second, observer='another-screen')), pending, reason='wrong_observer')
    check('wrong engineering unit', swap(replace(second, unit='encoder-count')), pending, reason='wrong_unit_or_encoding')
    check('outside position is not lack of reply', swap(replace(second, value=103)), pending, reason='position_outside')
    check('post-adoption ordering not certain', swap(replace(second, sampled=Stamp(110, 120))), pending,
          reason='sampling_not_proven_after_adoption')
    check('unknown reference epoch not reused', swap(replace(second, sampled=Stamp(126, 126, 'reference/run-2'))), pending,
          reason='reference_unknown')
    check('observed interval overlaps sampling', swap(replace(second, observed=Stamp(124, 128))), pending,
          reason='observation_order_not_proven')
    check('bound elapsed but state is unknown', replace(golden, feedback=(first,)), pending, reason='window_elapsed')
    boundary = replace(second, sampled=t(148), observed=t(160))
    check('observation deadline and age bounds inclusive', swap(boundary), accepted)
    check('one millisecond after observation deadline', swap(replace(boundary, sampled=t(149), observed=t(161))), pending,
          reason='observation_deadline')
    check('one millisecond beyond sample age limit', swap(replace(boundary, sampled=t(147))), pending,
          reason='feedback_too_old')
    check('earliest possible send tightens deadline', replace(swap(boundary), sent=Event(Stamp(99, 101))), pending,
          reason='observation_deadline')
    check('sample outside closed adoption assignment', replace(golden, selected=replace(selection, ended=t(126))), pending,
          reason='outside_adoption_epoch')
    print(f'PASS: {count} deterministic scenarios')


if __name__ == '__main__':
    run()
