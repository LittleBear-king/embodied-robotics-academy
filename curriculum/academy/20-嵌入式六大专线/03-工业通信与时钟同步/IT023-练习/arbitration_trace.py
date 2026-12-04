from dataclasses import dataclass, replace
from collections import Counter

TASK = ('fixture-origin', 'run-1', 'task-A')
REFERENCE = 'fixture-clock/run-1'
CATEGORIES = {'queue', 'arbitration_yield', 'other_occupancy', 'access_wait',
              'send_error', 'error_recovery', 'link_success'}


@dataclass(frozen=True)
class Span:
    identity: str
    phase: str
    lo: int
    hi: int
    key: tuple = TASK
    reference: str = REFERENCE
    retry_of: str | None = None


@dataclass(frozen=True)
class Ledger:
    status: str
    elapsed: int | None = None
    segments: tuple = ()
    yields: int = 0
    errors: int = 0
    linked_error_retries: int = 0
    issues: tuple = ()


@dataclass(frozen=True)
class Notice:
    at: int
    local_origin: bool | None = None
    same_socket: bool | None = None
    driver_echo_proven: bool = False
    independent_application: bool = False
    key: tuple = TASK
    reference: str = REFERENCE
    application_stage: str | None = None


def ledger(start, link_done, data):
    if link_done < start:
        return Ledger('conflict', issues=('reversed_outer_endpoints',))
    spans = tuple(s for s in data if s.key == TASK)
    if any(s.reference != REFERENCE for s in spans):
        return Ledger('unknown', issues=('unmapped_reference',))
    if any(s.phase not in CATEGORIES or not start <= s.lo < s.hi <= link_done for s in spans):
        return Ledger('conflict', issues=('invalid_span',))
    by_name = {s.identity: s for s in spans}
    if len(spans) != len(by_name):
        return Ledger('conflict', issues=('duplicate_span_identity',))
    ordered = sorted(spans, key=lambda s: s.lo)
    previous = start
    lengths = Counter()
    issues = set()
    proven_retry = set()
    for s in ordered:
        if s.lo < previous:
            return Ledger('conflict', issues=('overlapping_local_spans',))
        if s.lo > previous:
            lengths['unattributed'] += s.lo - previous
        lengths[s.phase] += s.hi - s.lo
        previous = s.hi
        if s.retry_of is not None:
            parent = by_name.get(s.retry_of)
            if (s.phase not in {'send_error', 'link_success', 'arbitration_yield'} or
                    parent is None or parent.phase != 'send_error' or parent.hi > s.lo or s.retry_of in proven_retry):
                issues.add('error_retry_link_unproved')
            else:
                proven_retry.add(s.retry_of)
    if previous < link_done:
        lengths['unattributed'] += link_done - previous
    if sum(lengths.values()) != link_done - start:
        raise AssertionError('temporal accounting')
    return Ledger('partial' if lengths['unattributed'] else 'accounted', link_done - start,
                  tuple(sorted(lengths.items())),
                  sum(s.phase == 'arbitration_yield' for s in spans),
                  sum(s.phase == 'send_error' for s in spans),
                  len(proven_retry), tuple(sorted(issues)))


def classify_notice(n):
    if n.same_socket is True:
        return 'conditional_tx_confirmation' if n.driver_echo_proven else 'same_socket_origin_only'
    if n.local_origin is True:
        return 'local_monitor_loopback'
    if (n.independent_application and n.key == TASK and
            n.application_stage in ('accepted', 'completed')):
        return 'matched_application'
    return 'source_unproved'


def application(link_done, limit, evaluate_at, notices):
    candidates = [n for n in notices
                  if n.reference == REFERENCE and n.at <= evaluate_at
                  and classify_notice(n) == 'matched_application']
    if any(n.at < link_done for n in candidates):
        return 'conflicting_order', None, None
    if not candidates:
        return ('unknown_after_window' if evaluate_at > link_done + limit else 'unknown_pending'), None, None
    first = min(candidates, key=lambda n: n.at)
    return ('timely' if first.at <= link_done + limit else 'observed_late'), first.at - link_done, first.application_stage


def run():
    checks = 0

    def check(title, observed, wanted):
        nonlocal checks
        if observed != wanted:
            raise AssertionError((title, observed, wanted))
        print(f'{title}: {observed}')
        checks += 1

    q = Span('queue', 'queue', 0, 20)
    outcome = Span('won', 'link_success', 80, 120)
    yield_case = (q, Span('gave', 'arbitration_yield', 20, 25), Span('other', 'other_occupancy', 25, 80), outcome)
    error_case = (q, Span('error-1', 'send_error', 20, 45), Span('settle', 'error_recovery', 45, 65),
                  Span('ready-later', 'access_wait', 65, 80), replace(outcome, retry_of='error-1'))
    wait_case = (q, Span('wait', 'access_wait', 20, 80), outcome)
    y, e, w = (ledger(0, 120, s) for s in (yield_case, error_case, wait_case))

    def core(x):
        return x.elapsed, x.yields, x.errors, x.linked_error_retries

    check('same endpoints despite different proved mechanisms',
          (core(y), core(e), core(w)), ((120, 1, 0, 0), (120, 0, 1, 1), (120, 0, 0, 0)))
    check('arbitration loss and winner occupancy not error time', dict(y.segments),
          {'queue': 20, 'arbitration_yield': 5, 'other_occupancy': 55, 'link_success': 40})
    check('separate real cost in the error fixture', dict(e.segments),
          {'queue': 20, 'send_error': 25, 'error_recovery': 20, 'access_wait': 15, 'link_success': 40})
    partial = ledger(0, 120, (outcome,))
    check('only last segment known means eighty unattributed',
          (partial.status, core(partial), dict(partial.segments)), ('partial', (120, 0, 0, 0), {'link_success': 40, 'unattributed': 80}))
    check('endpoints only cannot infer a full successful occupancy duration',
          ledger(0, 120, ()).segments, (('unattributed', 120),))
    check('wrong request phase cannot be assigned to this transaction',
          ledger(0, 120, (replace(error_case[1], key=('other', 'run-1', 'task-A')), outcome)).errors, 0)
    check('later success without explicit recovery relation is not a proved retry',
          core(ledger(0, 120, error_case[:-1] + (outcome,))), (120, 0, 1, 0))
    wrong = ledger(0, 120, yield_case[:-1] + (replace(outcome, retry_of='gave'),))
    check('retry reference cannot turn arbitration loss into error',
          (core(wrong), wrong.issues), ((120, 1, 0, 0), ('error_retry_link_unproved',)))
    combo = (q, Span('loss', 'arbitration_yield', 20, 25), Span('busy', 'access_wait', 25, 35),
             Span('fail', 'send_error', 35, 65), Span('recover', 'error_recovery', 65, 80),
             replace(outcome, retry_of='fail'))
    check('independently proved loss and error can coexist', core(ledger(0, 120, combo)), (120, 1, 1, 1))
    check('overlap cannot be hidden by balancing gap',
          ledger(0, 120, (q, Span('overlap', 'access_wait', 10, 50), outcome)).issues, ('overlapping_local_spans',))
    check('different reference remains unmapped',
          ledger(0, 120, (replace(outcome, reference='fixture-clock/run-2'),)).issues, ('unmapped_reference',))
    check('duplicate evidence not double counted', ledger(0, 120, (q, q, outcome)).issues, ('duplicate_span_identity',))

    monitor = Notice(135, local_origin=True, same_socket=False)
    origin_only = Notice(135, local_origin=True, same_socket=True)
    confirm = replace(origin_only, driver_echo_proven=True)
    remote = Notice(170, local_origin=False, independent_application=True, application_stage='accepted')
    check('read-only observation flag distinctions',
          tuple(classify_notice(r) for r in (monitor, origin_only, confirm, remote, Notice(170))),
          ('local_monitor_loopback', 'same_socket_origin_only', 'conditional_tx_confirmation',
           'matched_application', 'source_unproved'))
    check('positive local provenance overrides matching-looking app fields',
          classify_notice(replace(remote, local_origin=True)), 'local_monitor_loopback')
    check('even the sending-side confirmation is not app evidence',
          application(120, 60, 190, (monitor, confirm)), ('unknown_after_window', None, None))
    check('independently matched app receipt has bounded semantics',
          application(120, 60, 190, (confirm, remote)), ('timely', 50, 'accepted'))
    check('application acceptance is not completion',
          application(120, 60, 190, (replace(remote, application_stage='completed'),)), ('timely', 50, 'completed'))
    check('closed app deadline', application(120, 60, 190, (replace(remote, at=180),)), ('timely', 60, 'accepted'))
    check('one beyond app deadline proved late', application(120, 60, 190, (replace(remote, at=181),)), ('observed_late', 61, 'accepted'))
    check('missing past deadline remains unknown', application(120, 60, 181, ()), ('unknown_after_window', None, None))
    check('observation not yet visible at assessment time',
          application(120, 60, 169, (remote,)), ('unknown_pending', None, None))
    check('other request does not count', application(120, 60, 190, (replace(remote, key=('other', 'run-1', 'task-A')),)),
          ('unknown_after_window', None, None))
    check('wrong app reference no numeric inference',
          application(120, 60, 190, (replace(remote, reference='fixture-clock/run-2'),)), ('unknown_after_window', None, None))
    check('conflicting application ordering', application(120, 60, 190, (replace(remote, at=119),)),
          ('conflicting_order', None, None))
    check('late duplicate not treated as first visible evidence',
          application(120, 60, 190, (replace(remote, at=181), remote)), ('timely', 50, 'accepted'))
    check('same reply satisfies local deadline but not a total deadline',
          (170 - 120 <= 60, 170 - 0 <= 160), (True, False))
    print(f'PASS: {checks} deterministic checks')


if __name__ == '__main__':
    run()
