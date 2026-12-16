from functools import lru_cache
from itertools import combinations

ROWS = ((0, 0, 0, "A"), (0, 1, 0, "B"), (1, 0, 0, "C"), (1, 0, 1, "D"))

def fixed(rows):
    for size in range(4):
        for cols in combinations(range(3), size):
            signatures = {}
            for row in rows:
                key = tuple(row[j] for j in cols)
                signatures.setdefault(key, set()).add(row[3])
            if all(len(v) == 1 for v in signatures.values()):
                return size
    return None

def adaptive(rows, costs, columns=(0, 1, 2)):
    @lru_cache(None)
    def visit(rows, columns):
        if len({r[3] for r in rows}) <= 1:
            return 0
        values = []
        for j in columns:
            branches = [tuple(r for r in rows if r[j] == bit) for bit in (0, 1)]
            if not all(branches):
                continue
            results = [visit(b, tuple(k for k in columns if k != j)) for b in branches]
            if None not in results:
                values.append(costs[j] + max(results))
        return min(values, default=None)
    return visit(rows, columns)

def out(name, value):
    print(f"{name}={'-' if value is None else value}")

unit = (1, 1, 1)
out("fixed", fixed(ROWS))
out("adaptive", adaptive(ROWS, unit))
out("weighted", adaptive(ROWS, (2, 1, 3)))
out("missing_branch", adaptive(ROWS, unit, (0, 1)))
out("conflicting_clone", adaptive(ROWS + ((0, 0, 0, "D"),), unit))
out("same_verdict_clone", adaptive(ROWS + (ROWS[0],), unit))
