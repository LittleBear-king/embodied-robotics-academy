"""Model-only inference on fictional paper drawing tables."""
from fractions import Fraction as F

def fork(u, fixed=None):
    return (u if fixed is None else fixed, u)

def chain(u, fixed=None):
    a = u if fixed is None else fixed
    return (a, a)

def check(label, got, expected):
    if got != expected:
        raise AssertionError(f"{label}: {got!r} != {expected!r}")
    print(f"{label}: {got}")

f_obs = [fork(u) for u in (0, 1)]
c_obs = [chain(u) for u in (0, 1)]
check("passive clues match exactly", f_obs == c_obs, True)
check("two model rounds", f_obs, [(0, 0), (1, 1)])
check("passive conditional", F(sum(b for a, b in f_obs if a), sum(a for a, b in f_obs)), 1)
check("replace A in fork, same U", [fork(u, 0) for u in (0, 1)], [(0, 0), (0, 1)])
check("replace A in chain, same U", [chain(u, 0) for u in (0, 1)], [(0, 0), (0, 0)])
check("B mean after symbolic replacement in fork", F(sum(fork(u, 0)[1] for u in (0, 1)), 2), F(1, 2))
check("B mean after symbolic replacement in chain", F(sum(chain(u, 0)[1] for u in (0, 1)), 2), F(0))
check("only one A per group in passive data", [sorted({fork(u)[0]}) for u in (0, 1)], [[0], [1]])
rounds = ("I", "I", "II")
check("duplicate report count", len(rounds), 3)
check("unique round count", len(set(rounds)), 2)
check("unseen pairs do not prove impossibility", (0, 1) in [fork(u, 0) for u in (0, 1)], True)
