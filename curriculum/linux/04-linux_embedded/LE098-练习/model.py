import json
from pathlib import Path

STEPS = ("baseline","boundary","identity","function")
FLAGS = {"hazard":"stop-safety","invalid":"stop-evidence"}


def review(row):
    if type(row) is not dict or set(row) != {"scope","budget","stream"}:
        raise ValueError("card shape")
    scope, limit, cards = row["scope"],row["budget"],row["stream"]
    if (scope not in ("approved","unknown","denied") or type(limit) is not int or
            not 0 <= limit <= 9 or type(cards) is not list or
            any(c not in (*STEPS,"tick",*FLAGS) for c in cards)):
        raise ValueError("field shape")
    done = []
    n = 0
    outcome = None
    if scope != "approved":
        outcome = "stop-scope"
    elif limit == 0:
        outcome = "stop-budget"
    else:
        for n, card in enumerate(cards,1):
            if card in FLAGS:
                outcome = FLAGS[card]
            elif card != "tick":
                if card != STEPS[len(done)]:
                    outcome = "stop-order"
                else:
                    done.append(card)
                    if len(done) == len(STEPS):
                        outcome = "paper-complete"
            if outcome:
                break
            if n == limit:
                outcome = "stop-budget"
                break
    return {"decision":outcome or "paper-incomplete","consumed":n,"witnessed":done,
            "unused_symbols":len(cards)-n,"actual_trial":"not-run","permits_real_action":False}


if __name__ == "__main__":
    cases = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    print(json.dumps([review(c) for c in cases],sort_keys=True,indent=2))
