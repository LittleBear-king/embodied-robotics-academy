import json
from pathlib import Path

STEPS = ("pack","stage","try","health","commit")


def run(row):
    if type(row) is not dict or set(row) != {"package","fallback","events"}:
        raise ValueError("row schema")
    package, fallback, events = row["package"],row["fallback"],row["events"]
    if (package not in ("K","J") or fallback not in ("qualified","unsafe","unknown")
            or type(events) is not list or any(v not in (*STEPS,"fail") for v in events)):
        raise ValueError("field schema")
    accepted = []
    examined = 0
    status = "paper-prefix"
    official = "A"
    trial = None
    proposal = None
    for examined,event in enumerate(events,1):
        if event == "fail" and len(accepted) in (3,4):
            trial = None
            status = "paper-failure"
            proposal = "A" if fallback == "qualified" else "isolate"
            break
        if event != STEPS[len(accepted)]:
            status = "order-rejected"
            break
        if event == "pack" and package != "K":
            status = "package-rejected"
            break
        accepted.append(event)
        if event == "try":
            trial = "B"
        if event == "commit":
            official = "B"
            trial = None
            status = "paper-confirmed"
            break
    return {"status":status,"examined":examined,"accepted":accepted,
            "unused":len(events)-examined,"official":official,"trial":trial,"proposal":proposal,
            "actual_update":"not-run","permits_real_action":False}


if __name__ == "__main__":
    source = Path(__file__).with_name("cases.json")
    rows = json.loads(source.read_text(encoding="utf-8"))
    print(json.dumps([run(r) for r in rows],sort_keys=True,indent=2))
