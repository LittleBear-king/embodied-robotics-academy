"""Two fictional systems share one authored join contract; nothing executes."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Report:
    epoch: str
    transfer: str
    stage: str
    contract: str
    payload: str
    marker: str


STAGES = ("offer", "accept", "complete")


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def audit(plan, reports):
    expected = {}
    for epoch, transfer, contract, payload in plan:
        key = (epoch, transfer)
        need(key not in expected, "duplicate plan")
        expected[key] = (contract, payload)
    by_key = dict.fromkeys(expected)
    by_key = {key: {} for key in by_key}
    duplicates = foreign = 0
    for event in reports:
        key = (event.epoch, event.transfer)
        if key not in expected:
            foreign += 1
            continue
        need(event.stage in STAGES, "invalid stage")
        old = by_key[key].get(event.stage)
        if old is not None:
            need(old == event, "conflicting stage")
            duplicates += 1
        else:
            by_key[key][event.stage] = event
    verdict = {}
    for key, fields in by_key.items():
        if any((row.contract, row.payload) != expected[key] for row in fields.values()):
            verdict[key] = "identity-mismatch"
        elif any(stage not in fields for stage in STAGES):
            verdict[key] = "incomplete"
        elif fields["offer"].marker != "offered" or fields["accept"].marker != "accepted":
            verdict[key] = "invalid handoff"
        else:
            verdict[key] = "confirmed" if fields["complete"].marker == "ok" else "not-successful"
    return verdict, duplicates, foreign


def main():
    plan = [("E1", "A", "V1", "p"), ("E1", "B", "V1", "q"), ("E1", "C", "V1", "r")]
    reports = [
        Report("E1", "A", "complete", "V1", "p", "ok"),
        Report("E1", "A", "offer", "V1", "p", "offered"),
        Report("E1", "A", "accept", "V1", "p", "accepted"),
        Report("E1", "A", "accept", "V1", "p", "accepted"),
        Report("E1", "B", "offer", "V1", "q", "offered"),
        Report("E1", "B", "accept", "V1", "q", "accepted"),
        Report("E0", "B", "complete", "V1", "q", "ok"),
        Report("E1", "C", "offer", "V1", "r", "offered"),
        Report("E1", "C", "accept", "V1", "other", "accepted"),
        Report("E1", "C", "complete", "V1", "r", "ok"),
    ]
    expected = ({("E1", "A"): "confirmed", ("E1", "B"): "incomplete",
                 ("E1", "C"): "identity-mismatch"}, 1, 1)
    need(audit(plan, reports) == expected, "manual witness")
    need(audit(plan[::-1], reports[::-1]) == expected, "order witness")
    patched = reports + [Report("E1", "B", "complete", "V1", "q", "failed")]
    need(audit(plan, patched)[0][("E1", "B")] == "not-successful", "terminal failure")
    try:
        audit(plan, reports + [Report("E1", "A", "accept", "V1", "p", "denied")])
    except ValueError as err:
        need(str(err) == "conflicting stage", "wrong rejection")
    else:
        raise RuntimeError("conflict ignored")
    print("planned=3: A confirmed, B incomplete, C identity-mismatch; duplicates=1 foreign=1")
    print("reverse order unchanged; matching terminal failure for B is not success")
    print("conflicting stage rejected; no schedule timing, service, model or device")


if __name__ == "__main__":
    main()
