from itertools import product


def audit(key, expected, observed_key, count, sample_key, window, use, limit):
    work = ("UNKNOWN" if observed_key != key or count is None else
            "MATCH" if count == expected else "MISMATCH")
    if sample_key != key or window is None:
        age = "UNKNOWN"
    else:
        lo, hi = window
        if hi < lo or hi > use:
            age = "UNKNOWN"
        elif use - hi > limit:
            age = "STALE"
        elif use - lo <= limit:
            age = "FRESH"
        else:
            age = "UNKNOWN"
    gate = ("REJECT" if work == "MISMATCH" or age == "STALE" else
            "ADMIT" if (work, age) == ("MATCH", "FRESH") else "UNPROVEN")
    return work, age, gate


def main():
    k = ("area_A", 7, 12)
    old = ("area_A", 6, 12)
    other = ("area_B", 7, 12)

    def q(count=3, w=(8, 9), ck=k, sk=k):
        return audit(k, 3, ck, count, sk, w, 12, 4)

    cases = [
        (q(), ("MATCH", "FRESH", "ADMIT")),
        (q(w=(7, 9)), ("MATCH", "UNKNOWN", "UNPROVEN")),
        (q(w=(5, 7)), ("MATCH", "STALE", "REJECT")),
        (q(w=(8, 8)), ("MATCH", "FRESH", "ADMIT")),
        (q(w=(7, 7)), ("MATCH", "STALE", "REJECT")),
        (q(w=None), ("MATCH", "UNKNOWN", "UNPROVEN")),
        (q(w=(13, 13)), ("MATCH", "UNKNOWN", "UNPROVEN")),
        (q(w=(10, 9)), ("MATCH", "UNKNOWN", "UNPROVEN")),
        (q(w=(11, 13)), ("MATCH", "UNKNOWN", "UNPROVEN")),
        (q(2), ("MISMATCH", "FRESH", "REJECT")),
        (q(4), ("MISMATCH", "FRESH", "REJECT")),
        (q(0, None), ("MISMATCH", "UNKNOWN", "REJECT")),
        (q(None), ("UNKNOWN", "FRESH", "UNPROVEN")),
        (q(ck=old), ("UNKNOWN", "FRESH", "UNPROVEN")),
        (q(sk=old), ("MATCH", "UNKNOWN", "UNPROVEN")),
        (q(ck=other), ("UNKNOWN", "FRESH", "UNPROVEN")),
        (q(sk=other), ("MATCH", "UNKNOWN", "UNPROVEN")),
        (q(2, sk=old), ("MISMATCH", "UNKNOWN", "REJECT")),
        (q(None, (5, 7)), ("UNKNOWN", "STALE", "REJECT")),
    ]
    for i, (got, expected) in enumerate(cases, 1):
        if got != expected:
            raise AssertionError((i, got, expected))
    grid = 0
    for lo, hi, use, lim, count, ck, sk in product(
            range(8), range(8), range(8), range(5),
            (None, 2, 3, 4), (k, old), (k, other)):
        votes = {use - t <= lim for t in range(lo, hi + 1)} if sk == k and hi <= use else set()
        age = "UNKNOWN"
        if votes == {True}:
            age = "FRESH"
        if votes == {False}:
            age = "STALE"
        table = {None: "UNKNOWN", 2: "MISMATCH", 3: "MATCH", 4: "MISMATCH"}
        work = table[count] if ck == k else "UNKNOWN"
        gates = {
            "MISMATCH": ["REJECT", "REJECT", "REJECT"],
            "MATCH": ["ADMIT", "REJECT", "UNPROVEN"],
            "UNKNOWN": ["UNPROVEN", "REJECT", "UNPROVEN"],
        }
        gate = gates[work][("FRESH", "STALE", "UNKNOWN").index(age)]
        got = audit(k, 3, ck, count, sk, (lo, hi), use, lim)
        if got != (work, age, gate):
            raise AssertionError((lo, hi, use, lim, count, ck, sk, got))
        grid += 1
    print("SYNTHETIC ONLY: count and sample-age ledger; no interfaces, frames or live clocks")
    print(f"PASS: {len(cases)} fixed cases; {grid} independent finite-grid contrasts")


if __name__ == "__main__":
    main()
