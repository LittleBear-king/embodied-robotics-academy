"""Inert evidence records, no models or runtime routes."""
from dataclasses import dataclass

HARD = ("format", "semantics", "result", "coverage")
VALUES = {"pass", "fail", "unknown"}


@dataclass(frozen=True)
class Evidence:
    backend: str
    revision: str
    suite: str
    field: str
    verdict: str


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def audit(rows, backend, revision, suite):
    accepted = {}
    foreign = repeats = 0
    for row in rows:
        if (row.backend, row.revision, row.suite) != (backend, revision, suite):
            foreign += 1
            continue
        need(row.field in HARD and row.verdict in VALUES, "invalid field or verdict")
        if row.field in accepted:
            need(accepted[row.field] == row.verdict, "conflicting evidence")
            repeats += 1
        accepted[row.field] = row.verdict
    missing = tuple(key for key in HARD if accepted.get(key, "unknown") == "unknown")
    failed = tuple(key for key in HARD if accepted.get(key) == "fail")
    verdict = "rejected" if failed else "incomplete" if missing else "evidence-eligible"
    return verdict, missing, failed, foreign, repeats


def main():
    rows = [Evidence("M", "r1", "S", f, "pass") for f in HARD]
    rows += [Evidence("B", "r1", "S", f, "pass") for f in HARD if f != "semantics"]
    rows += [Evidence("B", "r0", "S", "semantics", "pass"),
             Evidence("B", "r1", "T", "semantics", "pass"),
             Evidence("B", "r1", "S", "format", "pass")]
    eligible = ("evidence-eligible", (), (), 6, 0)
    incomplete = ("incomplete", ("semantics",), (), 6, 1)
    need(audit(rows, "M", "r1", "S") == eligible, "primary witness")
    need(audit(rows, "B", "r1", "S") == incomplete, "backup witness")
    need(audit(rows[::-1], "B", "r1", "S") == incomplete, "permutation")
    new = rows + [Evidence("B", "r1", "S", "semantics", "pass")]
    need(audit(new, "B", "r1", "S") == ("evidence-eligible", (), (), 6, 1),
         "correct material completes backup")
    rejected = [r for r in new if (r.backend, r.revision, r.suite, r.field) !=
                ("B", "r1", "S", "result")] + [Evidence("B", "r1", "S", "result", "fail")]
    need(audit(rejected, "B", "r1", "S") == ("rejected", (), ("result",), 6, 1),
         "hard veto")
    try:
        audit(new + [Evidence("B", "r1", "S", "format", "fail")], "B", "r1", "S")
    except ValueError as error:
        need(str(error) == "conflicting evidence", "wrong rejection")
    else:
        raise RuntimeError("conflict was accepted")
    print("primary M r1/S: evidence-eligible")
    print("backup B r1/S: incomplete; matching semantics missing, foreign=6, repeats=1")
    print("matching semantics added: eligible; independent hard result failure: rejected")
    print("permutation unchanged; conflicting evidence rejected")
    print("synthetic descriptors only; no execution, routing, publication")


if __name__ == "__main__":
    main()
