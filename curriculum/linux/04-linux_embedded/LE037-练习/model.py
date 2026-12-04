"""Paper deferred-probe observer. Does not read or control real system logs."""
import json
from pathlib import Path

RESULTS = ("defer-supplier", "defer-other", "fatal", "ok")


def classify(target, rows):
    if (set(target) != {"consumer", "supplier", "generation"}
            or any(type(v) is not str or not v for v in target.values())
            or target["consumer"] == target["supplier"]):
        raise ValueError("invalid target")
    state = dict(phase="no-start", active=None, attempts=0, latest=None,
                 ready=False, ignored=0, history=[])
    last = 0
    for row in rows:
        if not isinstance(row, (tuple,list)) or len(row) != 5:
            raise ValueError("invalid record")
        seq, gen, node, event, attempt = row
        if (type(seq) is not int or seq <= last
                or any(type(x) is not str or not x for x in (gen,node,event))
                or event not in ("ready","start",*RESULTS)
                or (event == "ready" and attempt is not None)
                or (event != "ready" and (type(attempt) is not int or attempt <= 0))):
            raise ValueError("invalid shape or sequence")
        last = seq
        if (gen != target["generation"]
                or node != target["supplier" if event == "ready" else "consumer"]):
            state["ignored"] += 1
            continue
        phase = state["phase"]
        can_start = phase in ("no-start","pending-supplier","ready-no-retry","pending-other")
        paired = phase == "in-probe" and attempt == state["active"]
        respects_supplier = not ((event == "ok" and not state["ready"])
                                 or (event == "defer-supplier" and state["ready"]))
        if event == "ready" and not state["ready"]:
            state["ready"] = True
            if phase == "pending-supplier":
                state["phase"] = "ready-no-retry"
        elif event == "start" and can_start and attempt == state["attempts"] + 1:
            state.update(phase="in-probe", active=attempt, attempts=attempt)
        elif event in RESULTS and paired and respects_supplier:
            next_phase = {"ok":"bound", "defer-supplier":"pending-supplier",
                          "defer-other":"pending-other", "fatal":"fixed-failure"}[event]
            state.update(phase=next_phase, latest=event, active=None)
        else:
            return dict(status="invalid-trace", at=seq, **state)
        state["history"].append([seq, event, attempt])
    return dict(status="observed", at=None, **state)


if __name__ == "__main__":
    pack = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    for row in pack["cases"]:
        print(json.dumps(dict(name=row["name"], **classify(pack["target"],row["rows"])),
                         sort_keys=True))
