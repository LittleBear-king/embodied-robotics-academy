from itertools import product

REQ = ("key", "reason", "trail")
SCOPE = "paper-v1"
EVENTS = tuple((scope, rule, flag) for scope, rule, flag in product(
    (SCOPE, "paper-v2"), REQ, (0, 1)
))

def indexed(rows):
    keys = set(rows)
    return tuple(tuple(v for v in (0, 1) if (SCOPE, r, v) in keys) for r in REQ)

def projected(rows):
    grouped = []
    for rule in REQ:
        hits = sorted(v for s, r, v in rows if s == SCOPE and r == rule)
        grouped.append(tuple(v for j, v in enumerate(hits) if j == 0 or hits[j-1] != v))
    return tuple(grouped)

def decision(cells):
    if (0,) in cells:
        return "reject"
    if all(cell == (1,) for cell in cells):
        return "paper-pass"
    return "pending"

def proof(cells):
    observed = tuple(i for i, cell in enumerate(cells) if cell in ((0,), (1,)))
    worlds = []
    for pred in product((0,1), repeat=len(REQ)):
        if all(pred[i] == cells[i][0] for i in observed):
            worlds.append(all(pred))
    return "paper-pass" if all(worlds) else "pending" if any(worlds) else "reject"

def main():
    n = 0
    for width in range(5):
        for rows in product(EVENTS, repeat=width):
            a, b = indexed(rows), projected(rows)
            if a != b or decision(a) != proof(b):
                raise RuntimeError("table mismatch")
            n += 1
    a, b, c = ((SCOPE, r, 1) for r in REQ)
    fail = (SCOPE, "trail", 0)
    tests = [
        ((), "pending"), ((a,b,c), "paper-pass"), ((a,b), "pending"),
        ((a,b,("paper-v2","trail",1)), "pending"),
        ((a,b,fail), "reject"), ((a,b,c,fail), "pending"),
        (((SCOPE,"key",0),a,b,fail), "reject"),
        ((a,b,c,c,c), "paper-pass"),
    ]
    for rows, target in tests:
        if decision(indexed(rows)) != target or proof(projected(rows)) != target:
            raise RuntimeError("named test")
    print(f"ledgers={n} named={len(tests)} requirements={len(REQ)}")

if __name__ == "__main__":
    main()
