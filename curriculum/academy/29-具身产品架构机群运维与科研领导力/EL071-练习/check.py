TARGET = ("change-07", "sheet-B", "proof-2")
PANEL = {"reader", "index"}

def classify(records):
    approvals = set()
    blockers = set()
    for party, key, verdict in records:
        if party not in PANEL or key != TARGET:
            continue
        if verdict == "compatible":
            approvals.add(party)
        elif verdict == "object":
            blockers.add(party)
    if blockers:
        return "blocked"
    return "complete" if approvals == PANEL else "pending"

reader = ("reader", TARGET, "compatible")
index = ("index", TARGET, "compatible")
old = ("index", ("change-07", "sheet-B", "proof-1"), "compatible")
seen = ("index", TARGET, "received")
wrong = ("editor", TARGET, "compatible")
block = ("index", TARGET, "object")
cases = [
    ([], "pending"), ([reader, old], "pending"),
    ([reader, seen], "pending"), ([reader, reader, wrong], "pending"),
    ([reader, index], "complete"), ([index, reader], "complete"),
    ([reader, index, block], "blocked"),
    ([block, reader, index], "blocked"),
    ([reader, index, ("editor", TARGET, "object")], "complete"),
]
for i, (data, expected) in enumerate(cases, 1):
    answer = classify(data)
    if answer != expected:
        raise RuntimeError((i, answer, expected))
    print(i, answer)
