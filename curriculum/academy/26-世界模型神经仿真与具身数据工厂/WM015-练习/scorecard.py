"""Fictional paper-game evidence only, with no environment dependency."""
from itertools import product

VERSION = "paper-badges-v1"
H = 3
PUBLIC = ("mark", "pass", "wrong")
LABELS = (0, 1)
END = ("success", "rejected", "capped", "open")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verify(version, rows, claim):
    require(version == VERSION, "task identity mismatch")
    require(len(rows) <= H, "outside paper horizon")
    require(claim in END, "unknown terminal claim")
    for seen, note in rows:
        require(seen in PUBLIC, "unknown observation")
        require(type(note) is int and note in LABELS, "invalid private label")


def by_scan(version, rows, claim):
    verify(version, rows, claim)
    badges = 0
    first = "open"
    end_index = None
    for i, (seen, _) in enumerate(rows, 1):
        if seen == "wrong":
            first, end_index = "rejected", i
            break
        badges += seen == "mark"
        if badges == 2:
            first, end_index = "success", i
            break
        if i == H:
            first, end_index = "capped", i
    require(end_index is None or end_index == len(rows), "rows after terminal")
    require(first == claim, "claim lacks witness")
    return (first, end_index, badges)


def by_prefix(version, rows, claim):
    verify(version, rows, claim)
    hypothetic = []
    marks = [i for i, (seen, _) in enumerate(rows, 1) if seen == "mark"]
    errors = [i for i, (seen, _) in enumerate(rows, 1) if seen == "wrong"]
    if len(marks) >= 2:
        hypothetic.append((marks[1], "success"))
    if errors:
        hypothetic.append((errors[0], "rejected"))
    if len(rows) == H:
        hypothetic.append((H, "capped"))
    # Event rules at one index have priority over the cap.
    i, first = min(hypothetic, key=lambda item: (item[0], item[1] == "capped"),
                   default=(None, "open"))
    require(i is None or i == len(rows), "rows after terminal")
    require(first == claim, "claim lacks witness")
    return (first, i, sum(j <= (i or len(rows)) for j in marks))


def evaluate(f, version, rows, claim):
    try:
        return ("accepted", *f(version, rows, claim))
    except ValueError as error:
        return ("invalid", str(error))


def main():
    controls = (
        ((("mark", 0), ("mark", 1)), "success", ("accepted", "success", 2, 2)),
        ((("pass", 0), ("mark", 0), ("mark", 0)), "success", ("accepted", "success", 3, 2)),
        ((("pass", 1), ("pass", 1), ("mark", 1)), "capped", ("accepted", "capped", 3, 1)),
        ((("mark", 1), ("wrong", 0)), "rejected", ("accepted", "rejected", 2, 1)),
        ((("mark", 1),), "open", ("accepted", "open", None, 1)),
        ((("mark", 0), ("mark", 1), ("wrong", 0)), "rejected",
         ("invalid", "rows after terminal")),
        ((("pass", 1), ("pass", 1)), "success", ("invalid", "claim lacks witness")),
    )
    for f in (by_scan, by_prefix):
        for rows, claim, expected in controls:
            require(evaluate(f, VERSION, rows, claim) == expected, "wrong hand check")
        for version, rows, claim, message in (
            ("paper-badges-v2", (), "open", "task identity mismatch"),
            (VERSION, (("other", 0),), "open", "unknown observation"),
            (VERSION, (("mark", True),), "open", "invalid private label"),
            (VERSION, (("pass", 0),) * 4, "capped", "outside paper horizon"),
            (VERSION, (), "success by note", "unknown terminal claim"),
        ):
            require(evaluate(f, version, rows, claim) == ("invalid", message),
                    "wrong validation check")
    entries = tuple(product(PUBLIC, LABELS))
    count = 0
    for n in range(H + 1):
        for rows in product(entries, repeat=n):
            changed = tuple((s, 1 - note) for s, note in rows)
            for claim in END:
                a = evaluate(by_scan, VERSION, rows, claim)
                b = evaluate(by_prefix, VERSION, changed, claim)
                require(a == b, "dual evidence paths disagree or private labels leaked")
                count += 1
    print("finite_claim_comparisons", count)
    print("worked_or_boundary_cases", len(controls))
    print("format_negatives", 5)


if __name__ == "__main__":
    main()
