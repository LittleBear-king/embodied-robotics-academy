from itertools import product

import numpy as np

KEYS = ("p", "q", "b", "m", "pc")
STATES = tuple(product(range(4), range(2)))
TABLE = dict(zip(KEYS, (
    (0, 0, 1, 1, 0, 0, 1, 1),
    (0, 0, 0, 0, 1, 1, 1, 1),
    (0, 1, 0, 1, 0, 1, 0, 1),
    (0, 1, 0, 1, 1, 0, 1, 0),
    (1, 1, 0, 0, 1, 1, 0, 0),
)))
ANGLE, FACE = np.asarray(STATES).T
PCOL, QCOL = ANGLE % 2, ANGLE // 2
MODEL = dict(zip(KEYS, (PCOL, QCOL, FACE, np.bitwise_xor(QCOL, FACE), 1-PCOL)))
TASKS = (lambda s: s[0] % 2, lambda s: s[0], lambda s: s)


def require(test, message):
    if not test:
        raise RuntimeError(message)


def checked(records):
    records = tuple(records)
    for key, value in records:
        if key not in KEYS or type(value) is not int or value not in (0, 1):
            raise ValueError((key, value))
    return records


def scalar(records):
    records = checked(records)
    return tuple(state for i, state in enumerate(STATES)
                 if all(TABLE[key][i] == value for key, value in records))


def vector(records):
    records = checked(records)
    columns = [MODEL[key] == value for key, value in records]
    keep = np.all(np.column_stack(columns), axis=1) if columns else np.ones(8, bool)
    return tuple(STATES[i] for i in np.flatnonzero(keep))


def labels(states, task):
    return {task(s) for s in states}


def score(solver, records, key, task):
    branches = [solver(records + ((key, r),)) for r in (0, 1)]
    return max(len(labels(branch, task)) for branch in branches if branch)


def main():
    count = nonempty = queries = 0
    for answer in product((None, 0, 1), repeat=len(KEYS)):
        records = tuple((k, v) for k, v in zip(KEYS, answer) if v is not None)
        expected = scalar(records)
        require(expected == vector(records) == vector(reversed(records)), records)
        count += 1
        if not expected:
            continue
        nonempty += 1
        for key in KEYS:
            if key in dict(records):
                continue
            a, b = (vector(records + ((key, val),)) for val in (0, 1))
            require(set(a).isdisjoint(b) and set(a + b) == set(expected), (records, key))
            for task in TASKS:
                agree = score(scalar, records, key, task) == score(vector, records, key, task)
                require(agree, (records, key))
                queries += 1

    base = (("p", 1), ("m", 0))
    for solver in (scalar, vector):
        require(solver(()) == STATES, "omitted fields")
        require(solver(base) == ((1, 0), (3, 1)), "ambiguous pose")
        require(labels(solver(base), TASKS[0]) == {1}, "unique axis")
        require(solver(base + (("b", 1),)) == ((3, 1),), "unique pose")
        require(solver(base + (("pc", 1),)) == (), "conflict")
        require(solver(base + (("p", 1),)) == solver(base), "duplicate equal")
        require(solver(base + (("p", 0),)) == (), "duplicate conflict")
        require([score(solver, base, k, TASKS[2]) for k in ("q", "b", "pc")] == [1, 1, 2],
                "minimax with tie")
        for bad in ((("p", 2),), (("missing", 0),), (("b", False),)):
            try:
                solver(bad)
            except ValueError:
                pass
            else:
                raise RuntimeError(("accepted bad input", bad))
    print(f"paper only: {count} records, {nonempty} consistent, {queries} query/task comparisons")
    print("direct table, NumPy and 11 fixed checks per path agree")


if __name__ == "__main__":
    main()
