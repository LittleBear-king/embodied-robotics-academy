from fractions import Fraction as F
from itertools import product

SETS = {"quiet": (-2, -1, 1, 2), "mixed": (-2, -1, 1, 8),
        "zero": (0, 0, 0, 0)}
REF = F(8, 3)


def need(test, label):
    if not test:
        raise ValueError(label)


def exact_bill(xs, dynamic):
    need(bool(xs), "empty card")
    scan = setup = 0
    scale = REF
    if dynamic:
        t = 0
        for x in xs:
            scan += 1
            t = max(t, abs(x))
        if t:
            setup += 1
            scale = F(t, 3)
        else:
            scale = F(1)
    result = []
    for x in xs:
        q = min(3, max(-3, round(F(x)/scale)))
        result.append((q, abs(x - scale*q)))
    return scale, result, (scan, setup, len(result), len(result))


def independent(xs, dynamic):
    bound = sorted([0] + [abs(x) for x in xs])[-1]
    scale = (F(bound, 3) if bound else F(1)) if dynamic else REF
    opts = [(i*scale, i) for i in range(-3, 4)]
    records = []
    for x in xs:
        value, code = min(opts, key=lambda item: (abs(item[0]-x), item[1] % 2))
        records.append((code, abs(value-x)))
    return scale, records


def tariff(ledger):
    return sum(c*w for c, w in zip(ledger, (1, 2, 1, 1)))


def main():
    expected = {"quiet": (F(10, 3), 8, F(2, 3), 14),
                "mixed": (F(8, 3), 8, F(8, 3), 14),
                "zero": (F(0), 8, F(0), 12)}
    for name, xs in SETS.items():
        row = []
        for dynamic in (False, True):
            scale, records, ledger = exact_bill(xs, dynamic)
            need((scale, records) == independent(xs, dynamic), "reference")
            row.extend((sum(e for _, e in records), tariff(ledger)))
        need(tuple(row) == expected[name], f"{name}: {row}")
        print(name, *(str(x) for x in row))
    for xs in product(range(-3, 4), repeat=3):
        for dynamic in (False, True):
            s, r, bill = exact_bill(xs, dynamic)
            need((s, r) == independent(xs, dynamic), "enumeration")
            need(bill == ((3, int(any(xs)), 3, 3) if dynamic else (0, 0, 3, 3)), "bill")
    both = SETS["quiet"] + SETS["mixed"]
    j = exact_bill(both, True)
    parts = [exact_bill(SETS[n], True) for n in ("quiet", "mixed")]
    need(tariff(j[2]) == 26 and sum(tariff(p[2]) for p in parts) == 28, "partition")
    need(sum(e for _, e in j[1]) == 6 and sum(e for p in parts for _, e in p[1]) == F(10, 3), "error scope")
    for dynamic in (False, True):
        try:
            exact_bill((), dynamic)
        except ValueError as exc:
            need(str(exc) == "empty card", "bad reason")
        else:
            raise ValueError("empty accepted")
    print("343 triples, 686 branch checks, 3 table rows, 4 controls")


if __name__ == "__main__":
    main()
