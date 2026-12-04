"""Pure offline synthetic module/firmware evidence and ownership ledger."""
import json
from pathlib import Path


MODULE_GATES = ("found","compatible","trusted","dependencies","init")


def decide(card):
    trail = []
    mode = card["mode"]
    if mode == "external":
        for k in MODULE_GATES:
            if card["module"][k] is not True:
                return ("module-"+k, "none", trail)
            trail.append("module-"+k)
    elif mode == "builtin":
        if card["builtin"] is not True:
            return ("no-builtin-evidence","none",trail)
        trail.append("builtin")
    else:
        raise ValueError("unsupported mode")
    if card["match"] is not True:
        return ("no-match","none",trail)
    trail.append("match")
    readiness = card["provider"]
    if readiness not in ("ready","late","invalid"):
        raise ValueError("provider classification")
    if readiness != "ready":
        return ("provider-"+readiness,"none",trail)
    trail.append("provider-ready")
    expected = card["expected"]
    supplied = card["request"]
    if supplied is None:
        return ("image-missing","none",trail)
    for pair in (expected,supplied):
        if type(pair) is not list or len(pair) != 2 or any(type(x) is not str or not x for x in pair):
            raise ValueError("invalid image card")
    if type(card["device"]) is not str or not card["device"] or type(card["attempt"]) is not int or card["attempt"] < 0:
        raise ValueError("invalid attempt identity")
    borrows = card["borrows"]
    if type(borrows) is not int or not 0 <= borrows <= 2:
        raise ValueError("borrow count")
    trail.append("image-acquired")
    witness = [card["device"],card["attempt"],*expected]

    def observed(report):
        if (type(report) is not list or len(report)!=5
                or type(report[1]) is not int or report[:4] != witness
                or report[4] not in ("yes","no")):
            return "unknown"
        return report[4]

    decision = "identity"
    if supplied == expected:
        trail.append("identity")
        for kind in ("handoff","device_report"):
            status = observed(card[kind])
            if status != "yes":
                decision = kind+("-failed" if status=="no" else "-unproved")
                break
            trail.append(kind)
        else:
            decision = "ready-evidence"
    if borrows:
        trail.append("retained")
        tail = "wait"
    else:
        trail.append("release")
        tail = "released"
    return decision,tail,trail


def main():
    demo = json.loads(Path(__file__).with_name("cases.json").read_text())
    print(json.dumps(decide(demo),ensure_ascii=False))


if __name__=="__main__":
    main()
