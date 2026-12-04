import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path

def blob(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2).encode() + b"\n"

def digest(value):
    return hashlib.sha256(blob(value)).hexdigest()

def run(rows, rule, label, verified=True):
    ordered = sorted(rows.items())
    verdict = {k: None if x is None else (x >= 7 if rule == "ge" else x > 7)
               for k, x in ordered}
    count = sum(x is not None for _,x in ordered)
    yes = sum(v is True for v in verdict.values())
    core = {"verdict": verdict, "observed": count, "planned": len(rows),
            "passed": yes, "missing": len(rows)-count,
            "rate": str(Fraction(yes,count))}
    return {"input": digest(ordered), "rule": rule,
            "source_verified": verified, "core": core, "generator": label}

def compare(base, other):
    if other is None:
        return {"decision":"not_run"}
    tests = {"same_input": base["input"] == other["input"],
             "same_rule": base["rule"] == other["rule"],
             "same_core": base["core"] == other["core"],
             "same_bytes": blob(base) == blob(other)}
    if not other["source_verified"]:
        decision = "unverified_source"
    elif not tests["same_input"]:
        decision = "input_changed"
    elif not tests["same_rule"]:
        decision = "rule_changed"
    elif not tests["same_core"]:
        decision = "core_changed"
    else:
        decision = "byte_match" if tests["same_bytes"] else "representation_only"
    return tests | {"decision": decision, "report": other}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--new-dir", required=True, type=Path)
    dest = ap.parse_args().new_dir
    rows = dict(zip("甲乙丙丁戊", (8,7,4,9,None)))
    base = run(rows, "ge", "original")
    cases = {"author":run(rows,"ge","original"),
             "presentation":run(dict(reversed(list(rows.items()))),"ge","rebuilt"),
             "strict":run(rows,"gt","rebuilt"),
             "substitution":run(rows | {"甲":10},"ge","rebuilt"),
             "no_source":run(rows,"ge","rebuilt",False),
             "deleted_missing":run({k:v for k,v in rows.items() if v is not None},"ge","rebuilt"),
             "not_run":None}
    packed = {k:compare(base,v) for k,v in cases.items()}
    dest.mkdir()
    (dest/"report.json").write_bytes(blob(packed))

if __name__ == "__main__":
    main()
