import argparse
import json
from pathlib import Path

REQ = {
    "datum": ("model", "geom2", "paper"), "clamp": ("bom", "bom2", "paper"),
    "harness": ("model", "geom2", "paper"), "clearance": ("model", "geom2", "paper"),
    "strength": ("fixture", "geom2", "physical"), "cost": ("bom", "bom2", "paper"),
}
BLOCKING = {"datum", "clamp", "harness", "clearance", "strength"}


def status(req, records, scope):
    system, rev, level = REQ[req]
    hits = {tuple(row) for row in records if row[0] == req
            and tuple(row[1:4]) == (system, rev, level)}
    if req == "strength" and scope == "paper":
        return "DEFERRED_PHYSICAL"
    if not hits:
        return "MISSING_OR_INAPPLICABLE"
    if len(hits) != 1:
        return "CONFLICT"
    return "CONFIRMED" if hits.pop()[4] == "pass" else "COUNTEREXAMPLE"


def card(records, scope="paper"):
    flags = {req: status(req,records,scope) for req in REQ}
    relevant = BLOCKING - ({"strength"} if scope == "paper" else set())
    failed = sorted(req for req in relevant if flags[req] != "CONFIRMED")
    state = "BLOCKED" if failed else "PAPER_REVIEW_READY"
    # There are no physical records in this curriculum, and this function can
    # never authorize manufacture or energization, regardless of input.
    return {"gate": scope,"result":state,"status":flags,"blocking":failed,
            "real_release":"NOT_EVALUATED"}


def report():
    rows = [[req,*REQ[req],"pass"] for req in ("datum","clamp","harness","clearance","cost")]
    cases = {
        "paper":card(rows), "physical":card(rows,"physical"),
        "cost_missing":card(rows[:-1]), "exact_duplicate":card(rows+[rows[0]]),
        "datum_missing":card(rows[1:]),
        "stale_harness":card([r for r in rows if r[0]!="harness"]+
                             [["harness","model","geom1","paper","pass"]]),
        "wrong_source":card([r for r in rows if r[0]!="clamp"]+
                            [["clamp","model","bom2","paper","pass"]]),
        "clamp_conflict":card(rows+[["clamp","bom","bom2","paper","fail"]]),
        "harness_failed":card([r for r in rows if r[0]!="harness"]+
                              [["harness","model","geom2","paper","fail"]]),
        "no_strength_substitution":card(rows+[["strength","fixture","geom2","paper","pass"]],"physical"),
    }
    grid = []
    for bits in range(32):
        supplied = [r for i,r in enumerate(rows) if bits & (1<<i)]
        for paper in (False,True):
            res = card(supplied,"paper" if paper else "physical")
            grid.append([bits,paper,res["result"],res["blocking"]])
    return {"cases":cases,"grid":grid,"evidence":"SYNTHETIC_ONLY",
            "hardware":"NOT_RUN","purchases":"NOT_RUN","prints":"NOT_RUN"}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    args=p.parse_args()
    r=report()
    args.new_dir.mkdir(exist_ok=False)
    (args.new_dir/"report.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")


if __name__=="__main__":
    main()
