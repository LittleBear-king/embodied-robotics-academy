"""Fictional paper sorting and integer stopwatch tokens, not a benchmark."""
from fractions import Fraction
from itertools import product

MACHINES = ("paper-Q", "paper-R")
MODES = ("cold", "warm")
TRIALS = (1, 2)
CONTRACT = ("sort-v1", "cards-v1", "identity-preserved-v1", "paper-timer-v1",
            "elapsed-sheet-token-v1")
CARDS = (("B", 2), ("A", 1), ("C", 2))
REFERENCE = ("A", "B", "C")
KEYS = set(product(MACHINES, MODES, TRIALS))
LIMIT = 3


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def verify(contract, rows):
    need(contract == CONTRACT, "benchmark contract mismatch")
    seen = set()
    for machine, mode, trial, tokens, result in rows:
        key = (machine, mode, trial)
        need(type(trial) is int and key in KEYS, "invalid trial key")
        need(key not in seen, "duplicate trial")
        seen.add(key)
        need(type(tokens) is int and 1 <= tokens <= LIMIT, "invalid timing token")
        need(type(result) is tuple and all(type(x) is str for x in result),
             "invalid result format")
    need(seen == KEYS, "incomplete trial grid")


def by_sort(contract, rows):
    verify(contract, rows)
    expected = tuple(name for name, _ in sorted(CARDS, key=lambda item: item[1]))
    report = {}
    for machine, mode in product(MACHINES, MODES):
        group = [(tokens, result) for m, s, _, tokens, result in rows
                 if m == machine and s == mode]
        times = sorted(t for t, _ in group)
        n = len(times)
        valid = sum(output == expected for _, output in group)
        med = Fraction(times[(n - 1) // 2] + times[n // 2], 2)
        report[machine, mode] = (n, valid, min(times), med, max(times), med if valid == n else None)
    return report


def by_histogram(contract, rows):
    verify(contract, rows)
    expected = tuple(name for rank in (1, 2) for name, score in CARDS if score == rank)
    report = {}
    for machine, mode in product(MACHINES, MODES):
        counts = [0] * (LIMIT + 1)
        success = 0
        n = 0
        for m, s, _, tokens, result in rows:
            if (m, s) == (machine, mode):
                counts[tokens] += 1
                n += 1
                if result == expected:
                    success += 1

        def at_rank(rank):
            acc = 0
            for token, count in enumerate(counts):
                acc += count
                if rank < acc:
                    return token
            raise RuntimeError("invalid order statistic")

        med = Fraction(at_rank((n - 1) // 2) + at_rank(n // 2), 2)
        report[machine, mode] = (n, success, at_rank(0), med, at_rank(n - 1),
                                 med if success == n else None)
    return report


def reject(contract, rows, expected):
    for f in (by_sort, by_histogram):
        try:
            f(contract, rows)
        except ValueError as exc:
            need(str(exc) == expected, "wrong diagnostic")
        else:
            raise RuntimeError("invalid ledger accepted")


def main():
    keys = sorted(KEYS)
    base = [(*k, i % LIMIT + 1, REFERENCE) for i, k in enumerate(keys)]
    for f in (by_sort, by_histogram):
        result = f(CONTRACT, base)
        need(result["paper-Q", "cold"] == (2, 2, 1, Fraction(3, 2), 2, Fraction(3, 2)),
             "fractional median")
        faulty = base.copy()
        faulty[0] = (*keys[0], 1, ("A", "C", "B"))
        result = f(CONTRACT, faulty)
        need(result["paper-Q", "cold"] == (2, 1, 1, Fraction(3, 2), 2, None),
             "fast incorrect run passed")
        need(result["paper-R", "warm"] == f(CONTRACT, base)["paper-R", "warm"],
             "incorrectness crossed groups")
    reject(CONTRACT, base[:-1], "incomplete trial grid")
    reject(CONTRACT, base + base[:1], "duplicate trial")
    reject(CONTRACT, base[:-1] + [(keys[-1][0], "unknown", 1, 1, REFERENCE)],
           "invalid trial key")
    reject(CONTRACT, base[:-1] + [(*keys[-1], True, REFERENCE)], "invalid timing token")
    reject(CONTRACT, base[:-1] + [(*keys[-1], 3, "ABC")], "invalid result format")
    reject((*CONTRACT[:-1], "different stop boundary"), base, "benchmark contract mismatch")
    count = 0
    for values in product(range(1, LIMIT + 1), repeat=len(keys)):
        rows = [(*key, value, REFERENCE) for key, value in zip(keys, values)]
        need(by_sort(CONTRACT, rows) == by_histogram(CONTRACT, rows[::-1]),
             "dual timing summary mismatch")
        count += 1
    print("finite_cases", count)
    print("format_or_identity_negatives", 6)
    print("incorrect_result_gate", "validated")


if __name__ == "__main__":
    main()
