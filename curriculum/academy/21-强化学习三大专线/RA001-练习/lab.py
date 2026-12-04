"""An offline, deterministic, finite-horizon decision problem. No device I/O."""
from dataclasses import dataclass
from fractions import Fraction as F
from functools import cache
from itertools import product
import json


@dataclass(frozen=True)
class S:
    h: int
    ready: bool
    def __post_init__(self):
        if type(self.h) is not int or self.h < 1 or type(self.ready) is not bool:
            raise ValueError("invalid decision state")


def step(s, action):
    if action == 'finish':
        return (6 if s.ready else 2), None, 'finish'
    if action != 'prepare':
        raise ValueError("unknown action")
    if s.h == 1:
        return -1, None, 'deadline'
    return -1, S(s.h - 1, True), 'continue'


@cache
def best(s):
    return max(qvalue(s, a) for a in ('finish', 'prepare'))


def qvalue(s, a):
    r, nxt, why = step(s, a)
    return r + (0 if nxt is None else best(nxt))


def episode(h, chooser, cutoff=None):
    if cutoff is not None and (type(cutoff) is not int or cutoff < 1):
        raise ValueError('cutoff must be positive')
    s, trace = S(h, False), []
    while True:
        a = chooser(s)
        r, nxt, why = step(s, a)
        term = nxt is None
        trunc = not term and cutoff == len(trace)+1
        trace.append(dict(h=s.h, ready=s.ready, action=a, reward=r,
                          after=None if term else [nxt.h, nxt.ready],
                          terminated=term, truncated=trunc, reason=why))
        if term or trunc:
            return trace
        s = nxt


def oracle(s):
    # Simpler independent policy, proved for this task and horizon, not a learner.
    return 'prepare' if not s.ready and s.h > 1 else 'finish'


def blind_expected(p_long, p_prepare):
    if not (0 <= p_long <= 1 and 0 <= p_prepare <= 1):
        raise ValueError("invalid probability")
    return (1-p_prepare)*2 + p_prepare*(p_long*5 + (1-p_long)*(-1))


def completion_target(row, next_value):
    if row['terminated']:
        return F(row['reward'])
    if next_value is None:
        raise ValueError("a missing continuation estimate is not zero")
    return F(row['reward']) + F(next_value)


def report():
    long = episode(2, oracle)
    cut = episode(2, oracle, cutoff=1)[0]
    return dict(short=episode(1, oracle), long=long,
                optimal_mean=str(F(best(S(1,False))+best(S(2,False)), 2)),
                blind_equal_prior={str(p):str(blind_expected(F(1,2), p))
                    for p in (F(0),F(1,4),F(1,2),F(3,4),F(1))},
                truncated=cut, continued_target=str(completion_target(cut,6)))


if __name__ == '__main__':
    print(json.dumps(report(),ensure_ascii=False,sort_keys=True,indent=2))
