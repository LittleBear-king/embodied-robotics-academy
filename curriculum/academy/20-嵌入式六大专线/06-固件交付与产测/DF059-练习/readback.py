from dataclasses import dataclass
from fractions import Fraction
from itertools import product


@dataclass(frozen=True)
class Record:
    identity: tuple
    values: tuple


goal = Record(('paper-A', 'rule-1', 3), (2, 1))
points = (-2, 4)
gold = (-3, 9)


def compare(observed):
    if observed is None:
        return 'MISSING'
    if observed.identity != goal.identity:
        return 'WRONG_SCOPE'
    if observed.values != goal.values:
        return 'MISMATCH'
    return 'MATCH'


def assess(ack, stored, active, response):
    store_state = compare(stored)
    active_state = compare(active)
    if response is None:
        function = 'MISSING'
    elif response != gold:
        function = 'MISMATCH'
    else:
        function = 'MATCH'
    accepted = (ack and store_state == active_state == function == 'MATCH')
    return store_state, active_state, function, accepted


def evidence(record):
    gain, bias = record.values
    return tuple(gain * x + bias for x in points)


def check(actual, expected):
    if actual != expected:
        raise RuntimeError((actual, expected))


def main():
    old = Record(('paper-A', 'rule-1', 2), (1, 3))
    wrong = Record(('paper-B', 'rule-1', 3), (2, 1))
    mutant = Record(goal.identity, (1, 3))
    check(evidence(goal), (-3, 9))
    check(evidence(old), (1, 7))
    check(assess(True, goal, goal, gold), ('MATCH','MATCH','MATCH',True))
    check(assess(True, None, None, None), ('MISSING','MISSING','MISSING',False))
    check(assess(True, goal, old, evidence(old)), ('MATCH','WRONG_SCOPE','MISMATCH',False))
    check(assess(True, wrong, goal, gold), ('WRONG_SCOPE','MATCH','MATCH',False))
    check(assess(True, goal, mutant, gold), ('MATCH','MISMATCH','MATCH',False))
    check(assess(True, goal, goal, (-3, 7)), ('MATCH','MATCH','MISMATCH',False))
    check(assess(False, goal, goal, gold), ('MATCH','MATCH','MATCH',False))
    check(2 * 2 + 1, 1 * 2 + 3)
    candidates = [None, goal, old, wrong, mutant, Record(goal.identity, (2, 0))]
    responses = [None, gold, (-3, 7), (1, 7), (9, -3)]
    count = 0
    for ack, stored, active, response in product([False, True], candidates, candidates, responses):
        record_targets = {goal: 'MATCH', old: 'WRONG_SCOPE', wrong: 'WRONG_SCOPE',
                          mutant: 'MISMATCH', candidates[-1]: 'MISMATCH', None: 'MISSING'}
        if response is None:
            state = 'MISSING'
        else:
            lo_x, hi_x = points
            derivative = Fraction(response[1] - response[0], hi_x - lo_x)
            intercept = response[0] - derivative * lo_x
            state = 'MATCH' if (derivative, intercept) == (2,1) else 'MISMATCH'
        check(assess(ack,stored,active,response),
              (record_targets[stored],record_targets[active],state,
               (ack, stored, active, state) == (True, goal, goal, 'MATCH')))
        count += 1
    print(f'PASS fixed=10 independent={count} synthetic_only')


if __name__ == '__main__':
    main()
