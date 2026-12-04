import json
from pathlib import Path


def replay(capacity, events, mode):
    queued, accepted, rejected, handled = [], [], [], []
    peak = 0
    for verb, *parts in events:
        if verb == "add":
            token = parts[0]
            if len(queued) == capacity:
                if mode == "reject-new":
                    rejected.append(token)
                    continue
                queued.pop(0)
            queued.append(token)
            accepted.append(token)
        elif queued:
            handled.append(queued.pop(0))
        peak = max(peak, len(queued))
    missing = [token for token in accepted if token not in handled and token not in queued]
    return dict(peak=peak, accepted=accepted, rejected=rejected, handled=handled, pending=queued, missing=missing)


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    d = load()
    for mode in d["modes"]:
        r = replay(d["capacity"], d["events"], mode)
        state = "reject" if r["missing"] else "paper-bounded"
        print(f"{mode}: {state}; peak={r['peak']} handled={r['handled']} rejected={r['rejected']} missing={r['missing']}")
