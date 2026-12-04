"""Audit fictional module manifests only. No module or host access."""
import json
from pathlib import Path

FIELDS = ("cohort", "arch", "stamp")
RESULTS = {"pass", "fail", "unknown", "na"}


def text_or_empty(x):
    return x is None or (type(x) is str and bool(x))


def tri_flag(x):
    return x is None or type(x) is bool


def same(x, y):
    if x is None or y is None:
        return "unknown"
    return "pass" if x == y else "fail"


def combine(gates):
    if not gates or set(gates) - RESULTS:
        raise ValueError("invalid verdicts")
    if "fail" in gates:
        return "reject"
    return "hold" if "unknown" in gates else "accept"


def inspect_symbol(mode, complete, need, export):
    if export is None:
        return dict(export="fail" if complete is True else "unknown",
                    version="na" if mode is False else "unknown", stage="unknown", supplier=None)
    supplier, token, stage = export
    version = "na" if mode is False else same(need, token) if mode is True else "unknown"
    return dict(export="pass", version=version,
                stage={"ready":"pass","late":"fail","unknown":"unknown"}[stage],
                supplier=supplier)


def evaluate(target, module, inventory):
    if (set(target) != {*FIELDS, "versions"} or set(module) != {*FIELDS, "imports"}
            or set(inventory) != {"cohort", "complete", "exports"}
            or any(not text_or_empty(row[k]) for row in (module,target) for k in FIELDS)
            or not tri_flag(target["versions"]) or not tri_flag(inventory["complete"])
            or not text_or_empty(inventory["cohort"])):
        raise ValueError("invalid manifest shape")
    db = {}
    for name, supplier, token, stage in inventory["exports"]:
        if (not name or not supplier or not text_or_empty(name) or not text_or_empty(supplier)
                or not text_or_empty(token) or stage not in ("ready", "late", "unknown") or name in db):
            raise ValueError("ambiguous or malformed export")
        db[name] = (supplier,token,stage)
    declared = module["imports"]
    imports = {}
    for name, need in ([] if declared is None else declared):
        if not name or not text_or_empty(name) or not text_or_empty(need) or name in imports:
            raise ValueError("ambiguous or malformed import")
        imports[name] = need

    fixed = {k:same(target[k],module[k]) for k in FIELDS}
    fixed["inventory"] = "pass" if same(target["cohort"],inventory["cohort"]) == "pass" else "unknown"
    fixed["imports"] = "unknown" if declared is None else "pass"
    symbol = {}
    if fixed["inventory"] == "pass":
        symbol = {k:inspect_symbol(target["versions"],inventory["complete"],need,db.get(k))
                  for k,need in imports.items()}
    checks = list(fixed.values())
    checks.extend(row[k] for row in symbol.values() for k in ("export","version","stage"))
    return dict(decision=combine(checks), gates=fixed, symbols=symbol)


if __name__ == "__main__":
    packet = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    for case in packet["cases"]:
        result = evaluate(*[{**packet[k],**case.get(k,{})} for k in ("target","module","inventory")])
        print(json.dumps(dict(name=case["name"],**result), sort_keys=True))
