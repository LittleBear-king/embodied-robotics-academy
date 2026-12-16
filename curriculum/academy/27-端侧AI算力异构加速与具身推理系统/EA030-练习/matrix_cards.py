import json
from collections import Counter, defaultdict

ROWS = ("paper-a", "paper-b")
COLS = ("narrow", "middle", "wide", "extra")
OUT = {("paper-a", "extra")}
V = "rubric-v2"
RECORDS = (
    ("a1", "paper-a", "narrow", V, "output", "pass"),
    ("a1", "paper-a", "narrow", V, "output", "pass"),
    ("a2", "paper-a", "middle", V, "output", "fail"),
    ("a3", "paper-a", "wide", V, "format", "pass"),
    ("b1", "paper-b", "narrow", V, "output", "pass"),
    ("b2", "paper-b", "middle", V, "output", "pass"),
    ("b3", "paper-b", "middle", V, "output", "fail"),
    ("b4", "paper-b", "wide", V, "output", "pass"),
    ("b5", "paper-b", "extra", "rubric-v1", "output", "pass"),
    ("o1", "paper-a", "extra", V, "output", "pass"),
)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def matrix(records):
    planned = {(r,c) for r in ROWS for c in COLS}
    seen, groups, skipped = {}, defaultdict(set), Counter()
    for row in records:
        eid, r, c, version, stage, verdict = row
        require(verdict in {"pass", "fail"}, "invalid verdict")
        require((r,c) in planned, "unplanned cell")
        if eid in seen:
            require(seen[eid] == row, "evidence id conflict")
            skipped["duplicate"] += 1
            continue
        seen[eid] = row
        if (r,c) in OUT:
            skipped["out_of_scope"] += 1
        elif version != V:
            skipped["version"] += 1
        elif stage != "output":
            skipped["stage"] += 1
        else:
            groups[(r,c)].add(verdict)
    result = {}
    for cell in sorted(planned):
        signs = groups[cell]
        result[cell] = ("not_applicable" if cell in OUT else
                        "unknown" if not signs else "conflict" if len(signs)>1
                        else next(iter(signs)))
    common = [c for c in COLS if all(result[r,c] in {"pass","fail"} for r in ROWS)]
    return result, dict(skipped), common


def main():
    result, skipped, common = matrix(RECORDS)
    require(matrix(RECORDS[::-1]) == (result, skipped, common), "order invariance")
    require(Counter(result.values()) ==
            {"pass":3, "fail":1, "unknown":2, "conflict":1, "not_applicable":1}, "census")
    require(common == ["narrow"], "paired evidence")
    require(skipped == {"duplicate":1, "stage":1, "version":1, "out_of_scope":1}, "intake")
    try:
        matrix(RECORDS + (("a1", "paper-a", "narrow", V, "output", "fail"),))
    except ValueError as exc:
        require(str(exc) == "evidence id conflict", "refusal")
    else:
        raise ValueError("invalid overwrite")
    print(json.dumps({"rows": {r: {c: result[r,c] for c in COLS} for r in ROWS},
                      "skipped": skipped, "paired": common}, sort_keys=True))


if __name__ == "__main__":
    main()
