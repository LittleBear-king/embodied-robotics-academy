"""Fixed paper transaction evidence; never performs bus I/O."""

def classify(run, cards):
    marks = {name: set() for name in ("blocking", "sent", "coverage", "reply")}
    for scope, role, tick in cards:
        if scope != run:
            continue
        if role not in marks or type(tick) is not int or tick < 0:
            raise ValueError("invalid classroom card")
        marks[role].add(tick)

    sent = marks["sent"] & set(range(5))
    blocked = 4 in marks["blocking"]
    if len(sent) > 1 or (sent and blocked):
        return "conflict"
    if not sent:
        return "admission-blocked" if blocked else "insufficient"
    (start,) = sent
    if any(start < tick <= 8 for tick in marks["reply"]):
        return "matched"
    return "no-matched-reply" if 8 in marks["coverage"] else "insufficient"
