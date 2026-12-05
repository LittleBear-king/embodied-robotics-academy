import json
from pathlib import Path

STAGES = ("build","check","test")


def gate(cards, subject="A", policy="P"):
    if type(cards) is not list or subject not in ("A","B") or policy not in ("P","Q"):
        raise ValueError("batch schema")
    mask = dict.fromkeys(STAGES,0)
    excluded = []
    for index, card in enumerate(cards):
        if type(card) is not list or len(card) != 5:
            raise ValueError("card schema")
        stage, obj, rule, source, verdict = card
        if (stage not in STAGES or obj not in ("A","B") or rule not in ("P","Q")
                or source not in ("owner","guest") or verdict not in ("pass","fail","skipped")):
            raise ValueError("field schema")
        reasons = []
        if obj != subject:
            reasons.append("different-subject")
        if rule != policy:
            reasons.append("different-policy")
        if source != "owner":
            reasons.append("wrong-source")
        if verdict == "skipped":
            reasons.append("not-executed")
        if reasons:
            excluded.append([index,reasons])
        else:
            mask[stage] |= 1 if verdict == "pass" else 2
    stage_states = {name:("missing","pass","fail","conflict")[mask[name]] for name in STAGES}
    states = set(stage_states.values())
    overall = ("conflict" if "conflict" in states else "blocked" if "fail" in states else
               "pending" if "missing" in states else "paper-qualified")
    return {"overall":overall,"stages":stage_states,"excluded":excluded,
            "physical_validation":"not-run","permits_real_action":False}


if __name__ == "__main__":
    cards = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    print(json.dumps([gate(batch) for batch in cards], sort_keys=True, indent=2))
