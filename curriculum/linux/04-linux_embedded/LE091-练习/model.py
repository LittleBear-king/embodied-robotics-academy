import json
from pathlib import Path

FEATURES = ("vision", "record", "debug")
ROWS = (
    ("A1", "A", "base", (6,9,3), ((0,2),)),
    ("A2", "A", "option", (4,8,0), ()),
    ("B1", "B", "base", (0,7,2), ()),
)


def classify(card):
    if not isinstance(card, dict) or set(card) != {"id", "revision", "assembly", "demand"}:
        raise ValueError("card schema")
    if type(card["id"]) is not str or not card["id"]:
        raise ValueError("identifier")
    if card["revision"] not in (None,"A","B") or card["assembly"] not in (None,"base","option"):
        raise ValueError("identity schema")
    demand = card["demand"]
    if not isinstance(demand, list) or len(demand) != 3 or any(type(x) is not int or x < 0 for x in demand):
        raise ValueError("demand schema")
    evidence = {}
    minima = None
    for key, revision, assembly, limits, mutex in ROWS:
        if card["revision"] not in (None,revision) or card["assembly"] not in (None,assembly):
            continue
        minima = tuple(min(a,b) for a,b in zip(minima, limits)) if minima is not None else limits
        reasons = []
        for feature, amount, maximum in zip(FEATURES, demand, limits):
            if amount and not maximum:
                reasons.append("absent:" + feature)
            elif amount > maximum:
                reasons.append("limit:" + feature)
        for i,j in mutex:
            if demand[i] and demand[j]:
                reasons.append("mutex:" + FEATURES[i] + "+" + FEATURES[j])
        evidence[key] = reasons
    eligible = [key for key, reasons in evidence.items() if not reasons]
    classification = ("no-mapping" if not evidence else "unsupported-all" if not eligible
                      else "universal-paper" if len(eligible) == len(evidence) else "conditional")
    return {"id": card["id"], "classification":classification, "rows":evidence,
            "eligible":eligible, "marginal_minima":minima, "permits_real_action":False}


if __name__ == "__main__":
    data = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    print(json.dumps([classify(row) for row in data], sort_keys=True, indent=2))
