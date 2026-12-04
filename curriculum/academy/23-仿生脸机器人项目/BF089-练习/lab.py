"""Paper state machine only: no transport, real clock, or actuator."""
import argparse
import json
from pathlib import Path

# Each event is (kind, generation, local identity), in immutable audit order.
EVENTS = [
    ("submit", 1, "A"),
    ("submit", 1, "B"),
    ("commit", 1, "A"),
    ("disconnect", 1, None),
    ("reconnect", 2, None),
    ("submit", 1, "B"),
    ("commit", 1, "B"),
    ("submit", 2, "A"),
    ("commit", 2, "A"),
    ("cancel_ack", 2, "A"),
    ("cancel_ack", 1, "B"),
    ("commit", 2, "A"),
    ("cancel_ack", 1, "A"),
    ("cancel_ack", 1, "A"),
    ("submit", 2, "A"),
    ("disconnect", 1, None),
    ("submit", 2, "C"),
    ("disconnect", 2, None),
    ("submit", 2, "D"),
    ("reconnect", 2, None),
    ("reconnect", 3, None),
    ("cancel_ack", 3, "C"),
    ("submit", 3, "C"),
    ("cancel_ack", 2, "C"),
    ("cancel_ack", 2, "A"),
    ("commit", 3, "C"),
    ("submit", 3, "D"),
    ("submit", 3, "D"),
    ("commit", 3, "D"),
    ("commit", 3, "D"),
    ("cancel_ack", 2, "B"),
]


def replay(events):
    generation = 1
    online = True
    requests = {}
    cancel = {}
    history = []
    effects = []
    for kind, gen, name in events:
        k = (gen, name)
        seq = len(history) + 1
        emitted = []
        parent = None
        if kind == "disconnect":
            if not online or gen != generation:
                result = "IGNORED_DISCONNECT"
            else:
                online = False
                result = "FENCED"
                for key, state in requests.items():
                    if key[0] == gen and state in ("queued", "active"):
                        requests[key] = "revoked"
                        cancel[key] = (seq, False)
                        emitted.append(list(key))
        elif kind == "reconnect":
            if online or gen != generation + 1:
                result = "REFUSED_RECONNECT"
            else:
                generation, online = gen, True
                result = "NEW_SESSION"
        elif kind == "cancel_ack":
            if k not in cancel:
                result = "UNMATCHED_ACK"
            else:
                parent, done = cancel[k]
                result = "DUPLICATE_ACK" if done else "CANCEL_ACKED"
                cancel[k] = (parent, True)
        elif kind in ("submit", "commit"):
            if not online:
                result = "OFFLINE"
            elif gen != generation:
                result = "STALE_GENERATION"
            elif kind == "submit":
                result = "DUPLICATE_SUBMIT" if k in requests else "QUEUED"
                if result == "QUEUED":
                    requests[k] = "queued"
            elif requests.get(k) != "queued":
                result = "NOT_QUEUED"
            elif any(not done for _, done in cancel.values()):
                result = "WAIT_CANCEL_EVIDENCE"
            else:
                requests[k] = "active"
                result = "PAPER_COMMIT"
                effects.append([seq, gen, name])
        else:
            raise ValueError("unknown paper event")
        history.append(dict(seq=seq, event=[kind, gen, name], decision=result,
                            parent=parent, emitted=emitted,
                            epoch=generation, online=online))
    return dict(kind="BF089-paper-v1", history=history, paper_effects=effects)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--new-dir", type=Path)
    args = p.parse_args()
    out = json.dumps(replay(EVENTS), sort_keys=True, indent=2) + "\n"
    if args.new_dir is None:
        print(out, end="")
    else:
        args.new_dir.mkdir()
        (args.new_dir / "report.json").write_text(out, encoding="utf-8")
