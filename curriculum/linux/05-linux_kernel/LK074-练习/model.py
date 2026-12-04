"""Deterministic synthetic mapping ledger. No real addresses or devices."""
import json
from pathlib import Path


def validate(card, events):
    keys = {"ok", "device", "generation", "token", "size", "direction"}
    if type(card) is not dict or card.keys() != keys:
        raise ValueError("mapping card fields")
    if type(card["ok"]) is not bool or type(card["size"]) is not int or card["size"] <= 0:
        raise ValueError("mapping outcome/size")
    if type(card["generation"]) is not int or card["generation"] < 0:
        raise ValueError("generation")
    if not all(type(card[k]) is str and card[k] for k in ("device", "token")):
        raise ValueError("mapping identity")
    if card["direction"] not in ("入", "出"):
        raise ValueError("mapping direction")
    for e in events:
        if not isinstance(e, (tuple,list)) or not e:
            raise ValueError("event representation")
        fields = {"start": (str,int,str,str,str,int,int,str),
                  "finish": (str,int,str),
                  "unmap": (str,int,str,int,str)}
        if type(e[0]) is not str or e[0] not in fields:
            raise ValueError("event name")
        if tuple(type(x) for x in e[1:]) != fields[e[0]]:
            raise ValueError("event fields")


def record(card, events):
    """Events are complete synthetic inputs in the given order."""
    validate(card, events)
    state = "ready" if card["ok"] else "absent"
    task = None
    ledger = []
    owner = card["device"], card["generation"]
    mapping = card["token"], card["size"], card["direction"]
    for kind, dev, generation, *args in events:
        old = state
        if state in ("absent", "revoked"):
            decision = state
        elif (dev, generation) != owner:
            decision = "owner"
        elif kind == "start":
            domain, token, direction, off, length, job = args
            if state != "ready":
                decision = "stage"
            elif domain != "dma":
                decision = "domain"
            elif (token, direction) != (mapping[0], mapping[2]):
                decision = "mapping"
            elif off < 0 or off > mapping[1] or not 0 < length <= mapping[1] - off:
                decision = "range"
            elif not job:
                decision = "job"
            else:
                state, decision, task = "active", "start", job
        elif kind == "finish":
            if state != "active":
                decision = "stage"
            elif args[0] != task:
                decision = "job"
            else:
                state, decision = "done", "finish"
        elif tuple(args) != mapping:
            decision = "mapping"
        elif state == "active":
            decision = "busy"
        else:
            state, decision = "revoked", "unmap"
        ledger.append((old, decision, state))
    return state, ledger


def main():
    sample = json.loads(Path(__file__).with_name("cases.json").read_text())
    print(json.dumps(record(sample["map"], sample["events"]),ensure_ascii=False))


if __name__ == "__main__":
    main()
