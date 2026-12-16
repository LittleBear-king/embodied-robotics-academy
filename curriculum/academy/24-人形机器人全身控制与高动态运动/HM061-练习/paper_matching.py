"""Finite matching checks for static classroom paper cards."""
from functools import lru_cache
from itertools import combinations, permutations, product

GOOD = (frozenset((0, 1)), frozenset((0, 1)),
        frozenset((1, 2)), frozenset((2, 3)))
BAD = GOOD[:2] + (GOOD[0], frozenset((2, 3)))


def require(valid, reason):
    if not valid:
        raise RuntimeError(reason)


def deficiency(rows):
    best = 0
    witness = ()
    for size in range(1, len(rows) + 1):
        for subset in combinations(range(len(rows)), size):
            union = set().union(*(rows[i] for i in subset))
            shortage = size - len(union)
            if shortage > best:
                best, witness = shortage, subset
    return best, witness


def recursive_count(rows):
    @lru_cache(maxsize=None)
    def remaining(index, used):
        if index == len(rows):
            return 1
        return sum(remaining(index + 1, used | {right})
                   for right in rows[index] - used)
    return remaining(0, frozenset())


def by_permutations(rows, width):
    return [perm for perm in permutations(range(width), len(rows))
            if all(right in row for right, row in zip(perm, rows))]


def maximum_by_rows(rows, width):
    maximum = 0
    for choices in product(range(-1, width), repeat=len(rows)):
        active = [right for right in choices if right >= 0]
        if len(active) == len(set(active)) and all(
                right < 0 or right in row for right, row in zip(choices, rows)):
            maximum = max(maximum, len(active))
    return maximum


def allowed_in_completion(rows, i, j):
    if j not in rows[i]:
        return False
    reduced = tuple(row - {j} for k, row in enumerate(rows) if k != i)
    return deficiency(reduced)[0] == 0


def necessary(rows, i, j):
    if deficiency(rows)[0]:
        return None
    reduced = tuple(row - {j} if k == i else row for k, row in enumerate(rows))
    return deficiency(reduced)[0] > 0


def main():
    whole = by_permutations(GOOD, 4)
    require(whole == [(0, 1, 2, 3), (1, 0, 2, 3)], "paper completions")
    require(deficiency(BAD) == (1, (0, 1, 2)), "shortage certificate")
    require(maximum_by_rows(BAD, 4) == 3, "bad example maximum")
    require(necessary(BAD, 3, 3) is None, "no complete arrangement")
    picked = compulsory = 0
    for i, j in product(range(4), repeat=2):
        appears = any(p[i] == j for p in whole)
        always = all(p[i] == j for p in whole)
        require(allowed_in_completion(GOOD, i, j) == appears, "forced pair")
        require(necessary(GOOD, i, j) == always, "forbidden pair")
        picked += appears
        compulsory += always
    require((picked, compulsory) == (6, 2), "paper edge totals")
    require(recursive_count(()) == 1, "empty completion")
    checks = 0
    for bits in product((0, 1), repeat=9):
        rows = tuple(frozenset(j for j in range(3) if bits[3*i+j]) for i in range(3))
        witnesses = by_permutations(rows, 3)
        deficit, subset = deficiency(rows)
        require((not deficit) == bool(witnesses), "Hall existence")
        require(3 - deficit == maximum_by_rows(rows, 3), "max coverage")
        require(recursive_count(rows) == len(witnesses), "complete count")
        if subset:
            require(len(subset)-len(set().union(*(rows[i] for i in subset))) == deficit,
                    "explicit shortage")
        checks += 1
    print("PAPER full=2 participating=6 mandatory=2 failed_board_max=3")
    print(f"PASS exhaustive_boards={checks} complete_checks_per_board=3")


if __name__ == "__main__":
    main()
