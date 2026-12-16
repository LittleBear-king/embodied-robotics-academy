FIELDS = {"id", "steps", "tags", "state"}
STATES = {"ready", "hold"}


def canonical(raw):
    fields = {}
    for key, value in raw:
        if key not in FIELDS or key in fields:
            raise ValueError("key")
        fields[key] = value
    if fields.keys() != FIELDS:
        raise ValueError("missing")
    if not fields["id"] or fields["state"] not in STATES:
        raise ValueError("scalar")
    steps, tags = fields["steps"].split(","), fields["tags"].split(",")
    if not all(steps + tags) or len(tags) != len(set(tags)):
        raise ValueError("members")
    return fields["id"], tuple(steps), tuple(sorted(tags)), fields["state"]


def compare(left, right):
    try:
        a, b = canonical(left), canonical(right)
    except ValueError:
        return "invalid"
    if a[0] != b[0]:
        return "different-id"
    return "equal" if a == b else "different"


def check(name, base, variable, expected):
    actual = compare(base, variable)
    if actual != expected:
        raise RuntimeError((name, actual, expected))
    print(name, actual)


base = [("id", "A"), ("steps", "scan,read,scan"),
        ("tags", "blue,amber"), ("state", "ready")]
cases = [
    ("identity", base, "equal"),
    ("key-order", base[::-1], "equal"),
    ("tag-order", [*base[:2], ("tags", "amber,blue"), base[3]], "equal"),
    ("step-order", [base[0], ("steps", "read,scan,scan"), *base[2:]], "different"),
    ("step-multiplicity", [base[0], ("steps", "scan,read"), *base[2:]], "different"),
    ("tag-member", [*base[:2], ("tags", "blue,red"), base[3]], "different"),
    ("state", [*base[:3], ("state", "hold")], "different"),
    ("other-id", [("id", "B"), *base[1:]], "different-id"),
    ("duplicate-key", [*base, ("state", "ready")], "invalid"),
    ("duplicate-tag", [*base[:2], ("tags", "blue,blue"), base[3]], "invalid"),
    ("missing-state", base[:3], "invalid"),
    ("unknown-key", [*base, ("extra", "note")], "invalid"),
    ("empty-step", [base[0], ("steps", "scan,"), *base[2:]], "invalid"),
    ("unknown-state", [*base[:3], ("state", "new")], "invalid"),
]
for row in cases:
    check(row[0], base, row[1], row[2])
check("invalid-is-not-reflexive", cases[-1][1], cases[-1][1], "invalid")
check("combined-reorder", base, cases[2][1][::-1], "equal")
check("invalid-precedes-mismatch", base, [("id", "B"), *base[1:3]], "invalid")
