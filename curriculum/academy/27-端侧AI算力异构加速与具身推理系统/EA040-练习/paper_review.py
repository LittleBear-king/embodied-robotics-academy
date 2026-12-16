from fractions import Fraction as F
from itertools import product

GATES = ("identity", "shape", "score", "work", "replay")
OK, MISSING, FAIL = ("ok", "missing", "fail")
FIXTURES = {
    "ready": (OK,OK,OK,OK,OK), "absent": (OK,OK,OK,OK,MISSING),
    "quiet_failure": (OK,OK,FAIL,OK,OK),
    "mixed_evidence": (FAIL,OK,OK,MISSING,OK),
    "old_contract": (FAIL,OK,OK,OK,OK),
}
ERRORS = {"spread": (1,1,1,1,1,1,1,1), "hidden": (0,0,0,0,0,0,4,4)}


def need(test, label):
    if not test:
        raise ValueError(label)


def review(report):
    need(set(report) == set(GATES), "gate identity")
    need(set(report.values()) <= {OK,MISSING,FAIL}, "gate status")
    fail = tuple(k for k in GATES if report[k] == FAIL)
    unknown = tuple(k for k in GATES if report[k] == MISSING)
    return ("reject" if fail else "pending" if unknown else "paper-ready", fail, unknown)


def independent(states):
    severity = {OK:0,MISSING:1,FAIL:2}
    return ("paper-ready","pending","reject")[max(map(severity.get,states))]


def quality(errors):
    need(len(errors) == 8, "row count")
    return F(sum(errors),8),F(sum(errors[-2:]),2),max(errors)


def main():
    wanted = {"ready": ("paper-ready",(),()), "absent": ("pending",(),("replay",)),
              "quiet_failure": ("reject",("score",),()),
              "mixed_evidence": ("reject",("identity",),("work",)),
              "old_contract": ("reject",("identity",),())}
    for name, states in FIXTURES.items():
        result = review(dict(zip(GATES,states)))
        need(result == wanted[name], "hand row")
        print(name, *result)
    tally = {k:0 for k in ("paper-ready","pending","reject")}
    for states in product((OK,MISSING,FAIL),repeat=len(GATES)):
        report = dict(zip(GATES,states))
        out = review(report)
        need(out[0] == independent(states), "independent status")
        need(out == review(dict(reversed(tuple(report.items())))), "named identity")
        need(len(out[1])+len(out[2])+states.count(OK)==len(GATES), "partition")
        tally[out[0]]+=1
    need(tally=={"paper-ready":1,"pending":31,"reject":211}, "count")
    for name, row in ERRORS.items():
        e=quality(row)
        need(e == ((1,1,1) if name == "spread" else (1,4,4)), "group split")
        print(name, *(str(x) for x in e))
    for report,label in ((dict(zip(GATES[:4],(OK,)*4)),"gate identity"),
                         (dict(zip(GATES,("unknown",)*5)),"gate status")):
        try:
            review(report)
        except ValueError as exc:
            need(str(exc) == label, "wrong reason")
        else:
            raise ValueError("invalid report accepted")
    print("243 gate states; 243 reorder checks; 5 hand rows; 4 controls")


if __name__ == "__main__":
    main()
