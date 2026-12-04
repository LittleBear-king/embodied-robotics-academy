"""Finite fictional endpoint assignment; outputs are only paper certificates."""
from itertools import combinations, permutations

ROLES = ("observe","label","copy")
ENDPOINTS = ("a","b","c")

def audit(rows):
    if type(rows) is not tuple:
        raise ValueError("immutable synthetic rows required")
    allowed = {}
    for pair in rows:
        if type(pair) is not tuple or len(pair) != 2:
            raise ValueError("pair required")
        role, choices = pair
        if (role not in ROLES or role in allowed or type(choices) is not frozenset
                or not choices <= set(ENDPOINTS)):
            raise ValueError("unknown or duplicate finite role/endpoint")
        allowed[role] = choices
    if set(allowed) != set(ROLES):
        raise ValueError("complete frozen role set required")
    for n in range(1,len(ROLES)+1):
        for group in combinations(ROLES,n):
            pool = frozenset().union(*(allowed[r] for r in group))
            if len(pool) < len(group):
                return "infeasible", group, tuple(sorted(pool)), len(group)-len(pool)
    for placement in permutations(ENDPOINTS):
        witness = tuple(zip(ROLES,placement))
        if all(endpoint in allowed[role] for role,endpoint in witness):
            return "feasible", witness
    raise RuntimeError("unreachable for complete one-to-one synthetic contract")
