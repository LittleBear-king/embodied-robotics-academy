import json
from pathlib import Path

def replay(sample):
    top = sample["top"]
    free = [set() for _ in range(top + 1)]
    free[top].add(0)
    owned = {}
    rows = []
    for operation, label, order in sample["events"]:
        if operation == "take":
            if not 0 <= order <= top or label in owned:
                state = "invalid-request"
            else:
                source = next((n for n in range(order, top + 1) if free[n]), None)
                if source is None:
                    state = "no-block"
                else:
                    start = min(free[source])
                    free[source].remove(start)
                    while source > order:
                        source -= 1
                        free[source].add(start + (1 << source))
                    owned[label] = (start, order)
                    state = "taken"
        elif label not in owned:
            state = "unknown-owner"
        else:
            start, order = owned.pop(label)
            while order < top:
                partner = start ^ (1 << order)
                if partner not in free[order]:
                    break
                free[order].remove(partner)
                start = min(start, partner)
                order += 1
            free[order].add(start)
            state = "returned"
        coverage = [x for n, starts in enumerate(free) for start in starts for x in range(start, start + (1 << n))]
        coverage += [x for start, n in owned.values() for x in range(start, start + (1 << n))]
        if sorted(coverage) != list(range(1 << top)):
            raise AssertionError("paper units are not partitioned")
        counts = tuple(len(items) for items in free)
        rows.append((state, counts, sum(c * (1 << i) for i, c in enumerate(counts))))
    return rows

def cases():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__ == "__main__":
    for label, case in cases().items():
        print(label)
        for i, row in enumerate(replay(case), 1):
            print(i, *row)
