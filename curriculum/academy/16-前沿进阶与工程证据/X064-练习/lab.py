import argparse
import json
from pathlib import Path

END = 6
TRACES = {
    "spread": {
        0: [("accept","A"), ("start","A")],
        1: [("done","A"), ("accept","B"), ("start","B")],
        2: [("done","B"), ("accept","C"), ("start","C")],
        3: [("done","C"), ("accept","D"), ("start","D")],
        4: [("done","D")]},
    "burst": {
        0: [("accept","A"), ("accept","B"), ("accept","C"), ("accept","D"), ("start","A")],
        1: [("done","A"), ("start","B")],
        2: [("done","B"), ("start","C")],
        3: [("done","C"), ("start","D")],
        4: [("done","D")]},
    "mixed": {
        0: [("accept","A"), ("accept","B"), ("start","A")],
        1: [("reject","X"), ("accept","C")],
        2: [("request_cancel","C")],
        3: [("cancel","C"), ("done","A"), ("start","B"), ("accept","D")],
        4: [("done","B"), ("start","D")],
        5: [("accept","E")]},
    "wrong_epoch": None,
}


def simulate(events):
    if events is None:
        return {"reason": "wrong_epoch", "counts": None, "snapshots": None, "areas": None, "residences": None}
    state, entered, exited = {}, {}, {}
    counts = dict.fromkeys(("accept","start","done","cancel","reject","request_cancel"), 0)
    snapshots = []
    for tick in range(END+1):
        for event, job in events.get(tick, ()):
            old = state.get(job)
            if event == "accept" and old is None:
                state[job] = "waiting"
                entered[job] = tick
            elif event == "reject" and old is None:
                state[job] = "rejected"
            elif event == "start" and old == "waiting":
                state[job] = "running"
            elif event == "request_cancel" and old in ("waiting","running"):
                pass
            elif (event == "done" and old == "running" or
                  event == "cancel" and old in ("waiting","running")):
                state[job] = "terminal"
                exited[job] = tick
            else:
                raise ValueError("unsupported transition")
            counts[event] += 1
        w = sorted(k for k, v in state.items() if v == "waiting")
        r = sorted(k for k, v in state.items() if v == "running")
        if len(r) > 1 or len(w) + len(r) != counts["accept"] - counts["done"] - counts["cancel"]:
            raise ValueError("violated accounting")
        snapshots.append([tick, w, r])
    warea = sum(len(row[1]) for row in snapshots[:-1])
    rarea = sum(len(row[2]) for row in snapshots[:-1])
    residences = {job: [exited.get(job, END) - tick, job in exited] for job, tick in entered.items()}
    if warea + rarea != sum(pair[0] for pair in residences.values()):
        raise ValueError("area-residence discrepancy")
    return {"reason": None, "counts": counts, "snapshots": snapshots,
            "areas": [warea, rarea, warea + rarea], "residences": residences}


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--new-dir", type=Path, required=True)
    args = cli.parse_args()
    summary = {key: simulate(value) for key, value in TRACES.items()}
    args.new_dir.mkdir()
    (args.new_dir / "report.json").write_text(json.dumps(summary, sort_keys=True, indent=2)+"\n",
                                               encoding="utf-8")


if __name__ == "__main__":
    main()
