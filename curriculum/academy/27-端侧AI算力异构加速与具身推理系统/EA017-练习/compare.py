import json

BEFORE = (
    ("two", "literal", 2), ("three", "literal", 3),
    ("factor", "add", "two", "three"),
    ("gross", "mul", "x", "factor"),
    ("label_amount", "copy", "gross"),
    ("unused", "add", "two", "x"),
    ("delta", "sub", "label_amount", "y"),
)
AFTER = (
    ("five", "literal", 5),
    ("amount", "mul", "x", "five"),
    ("balance", "sub", "amount", "y"),
)
OLD = (("poster", "delta"), ("ledger", "label_amount"))
NEW = (("poster", "balance"), ("ledger", "amount"))
OPS = {"add": (2, int.__add__), "mul": (2, int.__mul__),
       "sub": (2, int.__sub__), "copy": (1, lambda a: a)}


def require(test, label):
    if not test:
        raise ValueError(label)


def inspect(nodes, outputs):
    deps = {"x": (), "y": ()}
    for name, op, *args in nodes:
        require(name not in deps, "duplicate")
        if op == "literal":
            require(len(args) == 1 and type(args[0]) is int, "literal")
            deps[name] = ()
        else:
            require(op in OPS and len(args) == OPS[op][0], "operator/arity")
            require(all(a in deps for a in args), "forward or missing")
            deps[name] = args
    require(len({key for key, _ in outputs}) == len(outputs), "duplicate output")
    per_output = {}
    for key, slot in outputs:
        visited = set()
        pending = [slot]
        while pending:
            v = pending.pop()
            require(v in deps, "missing output value")
            if v not in visited:
                visited.add(v)
                pending.extend(deps[v])
        per_output[key] = visited
    return per_output


def evaluate(nodes, outputs, x, y):
    values = {"x": x, "y": y}
    for name, op, *args in nodes:
        values[name] = (args[0] if op == "literal"
                        else OPS[op][1](*(values[a] for a in args)))
    return {key: values[v] for key, v in outputs}


def same_keys(a, b):
    return {k for k, _ in a} == {k for k, _ in b}


def main():
    old_rel = inspect(BEFORE, OLD)
    new_rel = inspect(AFTER, NEW)
    require(same_keys(OLD, NEW), "signature")
    require(old_rel["poster"] & {"x", "y"} == new_rel["poster"] & {"x", "y"}
            == {"x", "y"}, "poster dependencies")
    require(old_rel["ledger"] & {"x", "y"} == new_rel["ledger"] & {"x", "y"}
            == {"x"}, "ledger dependencies")
    require("unused" not in set.union(*old_rel.values()), "unused is unreachable")
    require([len(q) for q in (BEFORE, AFTER)] == [7, 3], "node inventory")
    for x in range(-4, 5):
        for y in range(-4, 5):
            want = {"poster": 5*x - y, "ledger": 5*x}
            require(evaluate(BEFORE, OLD, x, y) == want, "before")
            require(evaluate(AFTER, NEW, x, y) == want, "after")
    missing = NEW[:1]
    inspect(AFTER, missing)
    require(not same_keys(OLD, missing), "missing output negative")
    swapped = (("poster", "amount"), ("ledger", "balance"))
    inspect(AFTER, swapped)
    require(evaluate(AFTER, swapped, 2, 0) == evaluate(AFTER, NEW, 2, 0),
            "weak witness")
    require(evaluate(AFTER, swapped, 2, 3) != evaluate(AFTER, NEW, 2, 3),
            "wrong port negative")
    try:
        inspect(AFTER[::-1], NEW)
    except ValueError as e:
        require(str(e) == "forward or missing", "order diagnostic")
    else:
        raise ValueError("forward reference negative")
    print(json.dumps({"nodes": [7, 3], "pairs": 81,
                      "old_ancestors": {k: sorted(v) for k, v in old_rel.items()},
                      "new_ancestors": {k: sorted(v) for k, v in new_rel.items()},
                      "sample": evaluate(AFTER, NEW, 2, 3), "controls": 4},
                     sort_keys=True))


if __name__ == "__main__":
    main()
