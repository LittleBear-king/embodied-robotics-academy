from itertools import product

POLICIES = ("old", "strict", "reason", "partial")


def validate(item):
    stock, held, count, opened = item
    if (type(stock) is not int or type(held) is not int
            or type(count) is not int or type(opened) is not bool
            or not 0 <= held <= stock <= 3 or not 1 <= count <= 3):
        raise ValueError("bad paper request")


def receipt(item, recipe):
    validate(item)
    if recipe not in POLICIES:
        raise ValueError("unknown proposal")
    stock, held, wanted, opened = item
    available = stock - held
    if recipe == "reason" and wanted > available:
        return "short", 0, stock
    if not opened:
        return "closed", 0, stock
    enough = wanted < available if recipe == "strict" else wanted <= available
    if enough:
        return "ok", wanted, stock - wanted
    if recipe == "partial" and available > 0:
        return "partial", available, held
    return "short", 0, stock


def oracle(item, recipe):
    # Independent reference: count free marks, then test membership of request sizes.
    stock, held, requested, opened = item
    free_marks = [mark for mark in range(stock) if mark >= held]
    takeable = set(range(1, len(free_marks) + 1))
    if recipe == "strict":
        takeable = set(range(1, len(free_marks)))
    if recipe == "reason" and not opened:
        return ("closed" if requested in takeable else "short"), 0, stock
    if not opened:
        return "closed", 0, stock
    if requested in takeable:
        chosen = free_marks[:requested]
        return "ok", len(chosen), stock - len(chosen)
    if recipe == "partial" and free_marks:
        return "partial", len(free_marks), stock - len(free_marks)
    return "short", 0, stock


def require(actual, expected, label):
    if actual != expected:
        raise RuntimeError(f"{label}: {actual!r} != {expected!r}")


def project(item, reply):
    _, delivered, left = reply
    return delivered > 0, delivered == item[2], left


cases = [(stock, held, request, opened)
         for stock, request, opened in product(range(4), range(1, 4), (False, True))
         for held in range(stock + 1)]
require(len(cases), 60, "old domain size")
statistics = {}
for recipe in POLICIES[1:]:
    visible, any_taken, all_taken, remaining, relaxed = (set() for _ in range(5))
    expected = set()
    for item in cases:
        stock, held, requested, opened = item
        a, b = receipt(item, "old"), receipt(item, recipe)
        require(a, oracle(item, "old"), "old oracle")
        require(b, oracle(item, recipe), "proposal oracle")
        status, delivered, left = b
        require(0 <= delivered <= min(stock - held, requested)
                and left == stock - delivered and left >= held, True, "inventory bound")
        for old_value, new_value, target in zip((a,) + project(item, a),
                                                (b,) + project(item, b),
                                                (visible, any_taken, all_taken, remaining)):
            if old_value != new_value:
                target.add(item)
        if 0 < delivered < requested:
            relaxed.add(item)
        if recipe == "strict":
            condition = opened and held + requested == stock
        elif recipe == "reason":
            condition = not opened and held + requested > stock
        else:
            condition = opened and held < stock < held + requested
        if condition:
            expected.add(item)
    require(visible, expected, "exact change set")
    statistics[recipe] = tuple(map(len, (visible, any_taken, all_taken, remaining, relaxed)))

want = {"strict": (6, 6, 6, 6, 0), "reason": (20, 0, 0, 0, 0),
        "partial": (8, 8, 0, 8, 8)}
require(statistics, want, "manual partition")
require(receipt((3, 1, 2, True), "strict"), ("short", 0, 3), "equal boundary")
require(receipt((3, 1, 3, False), "reason"), ("short", 0, 3), "dual refusal")
require(receipt((3, 1, 3, True), "partial"), ("partial", 2, 1), "atomic change")

bad = [((4, 0, 1, True), "old"), ((2, 3, 1, True), "old"),
       ((3, 0, 0, True), "old"), ((3, 0, 1, 1), "old"),
       ((True, 0, 1, True), "old"), ((3, 0, 1, True), "other")]
for item, recipe in bad:
    try:
        receipt(item, recipe)
    except ValueError:
        continue
    raise RuntimeError("invalid paper request accepted")

print("visible any_taken all_taken remaining atomic_relaxed")
for recipe, value in statistics.items():
    print(recipe, *value)
print(f"domain={len(cases)} proposal_checks={len(cases) * 3} invalid={len(bad)}")
