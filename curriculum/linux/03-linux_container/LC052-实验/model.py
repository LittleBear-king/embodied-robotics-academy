import json
from pathlib import Path

MODES = {"drop-before", "drop-after", "reply", "deny", "unverified-read"}
DELAYS = (0, 2, 5)


def replay(f):
    target = f["wanted"]
    actual = f["initial"]
    generation = f["generation"]
    variants = f["attempts"]
    if (target not in ("blue", "green") or actual not in ("blue", "green")
            or type(generation) is not int or generation < 1
            or len(variants) != len(DELAYS) or any(x not in MODES for x in variants)):
        raise ValueError("fixture shape")
    wanted_key = ("caption", generation, target)
    seen = set()
    trace = []
    attempts = 0
    effects = 0
    observed = actual
    status = "equal"
    for t, delivery in zip(DELAYS, variants):
        if observed == target:
            status = "equal"
            break
        delta = "unknown" if observed is None else "different"
        attempts += 1
        before = actual
        if delivery == "deny":
            trace.append([t, delta, list(wanted_key), "denied", before, before, None, "stop"])
            observed = None
            status = "blocked"
            break
        if delivery != "drop-before" and wanted_key not in seen:
            actual = target
            effects += 1
            seen.add(wanted_key)
        ack = "timeout" if delivery.startswith("drop-") else "accepted"
        observed = actual if delivery == "reply" else None
        status = "equal" if observed == target else "pending"
        trace.append([t, delta, list(wanted_key), ack, before, actual, observed, status])
        if status == "equal":
            break
    else:
        status = "budget-exhausted" if observed != target else "equal"
    return dict(status=status, attempts=attempts, effects=effects,
                wanted=target, observed=observed, trace=trace)


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    for f in load():
        print(f["name"], json.dumps(replay(f)))
