from itertools import product

def band(policy, a, b, oldest=None):
    if not (a[0] < b[0]):
        raise ValueError("endpoint order")
    if a[1] != b[1] or a[2] is None or b[2] is None or b[2] < a[2]:
        return (a[0], b[0]), "UNVERIFIED"
    if a[2] == b[2]:
        return None, "NO_LOCAL_GAP"
    if policy == "OVERWRITE" and oldest is not None:
        # Explicitly supplied earliest vulnerable origin, not surviving oldest.
        return (min(a[0], oldest), b[0]), "LOSS"
    if policy == "REJECT":
        return (a[0], b[0]), "LOSS"
    return None, "UNBOUNDED_PREFIX"

def query(t, positive, covered, gaps):
    if positive:
        return "PRESENT"
    if not covered or any(g is None or g[0] <= t < g[1] for g in gaps):
        return "UNKNOWN"
    return "NOT_OBSERVED_AT_POINT"

def simulate(policy):
    q, exported, lost = [], [], []
    for t in range(8):
        if t in (1, 2, 3, 4, 5):
            if len(q) == 3:
                if policy == "REJECT":
                    lost.append((t, t))
                    continue
                lost.append((q.pop(0), t))
            q.append(t)
        if t in (0, 6, 7):
            exported.extend(q)
            q.clear()
    return exported, lost

def need(x, y):
    if x != y:
        raise AssertionError((x, y))

def main():
    examples = [
        (simulate("REJECT"), ([1, 2, 3], [(4, 4), (5, 5)])),
        (simulate("OVERWRITE"), ([3, 4, 5], [(1, 4), (2, 5)])),
        (band("REJECT", (4, "A", 0), (6, "A", 2)), ((4, 6), "LOSS")),
        (band("OVERWRITE", (4, "A", 0), (6, "A", 2), 1), ((1, 6), "LOSS")),
        (band("OVERWRITE", (4, "A", 0), (6, "A", 2)), (None, "UNBOUNDED_PREFIX")),
        (band("REJECT", (4, "A", 2), (6, "A", 1)), ((4, 6), "UNVERIFIED")),
        (band("REJECT", (4, "A", 0), (6, "B", 0)), ((4, 6), "UNVERIFIED")),
        (band("REJECT", (4, "A", None), (6, "A", 0)), ((4, 6), "UNVERIFIED")),
        (band("REJECT", (4, "A", 0), (6, "A", 0)), (None, "NO_LOCAL_GAP")),
        (query(4, False, True, [(4, 6)]), "UNKNOWN"),
        (query(5, True, True, [(4, 6)]), "PRESENT"),
        (query(6, False, True, [(4, 6)]), "NOT_OBSERVED_AT_POINT"),
        (query(6, False, False, []), "UNKNOWN"),
        (query(0, False, True, [None]), "UNKNOWN"),
        (query(3, False, True, [(1, 6)]), "UNKNOWN"),
        (query(7, False, True, [(4, 6), (6, 8)]), "UNKNOWN"),
    ]
    for x, y in examples:
        need(x, y)
    intervals = [(a, b) for a in range(6) for b in range(a+1, 7)]
    n = 0
    for a, b, t, positive, covered in product(intervals, intervals, range(8), (False, True), (False, True)):
        invalid = set(range(*a)) | set(range(*b))
        certificate = (set(range(8)) if covered else set()) - invalid
        expected = {True: "PRESENT", False: "NOT_OBSERVED_AT_POINT" if t in certificate else "UNKNOWN"}[positive]
        need(query(t, positive, covered, [a, b]), expected)
        n += 1
    print(f"SYNTHETIC ONLY PASS: {len(examples)} fixed cases; {n} independent union contrasts")
    print("Same loss delta=2 / REJECT intent band=4..5 / OVERWRITE possible origin band=1..5")

if __name__ == "__main__":
    main()
