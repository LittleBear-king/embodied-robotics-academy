from pathlib import Path
import json
import sys

def check(ok, name):
    if not ok:
        raise SystemExit(name)

p = json.loads(Path(sys.argv[1]).read_text())
expected = {
    "author": ("byte_match", 5, 4, 3, "3/4", (1,1,1,1)),
    "presentation": ("representation_only", 5, 4, 3, "3/4", (1,1,1,0)),
    "strict": ("rule_changed", 5, 4, 2, "1/2", (1,0,0,0)),
    "substitution": ("input_changed", 5, 4, 3, "3/4", (0,1,1,0)),
    "no_source": ("unverified_source", 5, 4, 3, "3/4", (1,1,1,0)),
    "deleted_missing": ("input_changed", 4, 4, 3, "3/4", (0,1,0,0)),
}
check(set(p)==set(expected)|{"not_run"}, "case keys")
check(p["not_run"] == {"decision":"not_run"}, "no invented result")
for k, exp in expected.items():
    r=p[k]
    c=r["report"]["core"]
    check((r["decision"], c["planned"], c["observed"], c["passed"], c["rate"],
           tuple(r["same_"+f] for f in ("input","rule","core","bytes"))) == exp,k)
    truth = dict(zip("甲乙丙丁", (True,k!="strict",False,True)))
    if k != "deleted_missing":
        truth["戊"] = None
    check(c["verdict"] == truth and c["missing"] == int("戊" in truth), k+" rows")
print("independent hand table: six executed cases and one unrun")
