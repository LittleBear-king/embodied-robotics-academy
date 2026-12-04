"""Offline symbolic I2C read-sketch checker. No external or device interface."""
from fractions import Fraction
import json
from pathlib import Path

BOUNDARY = {"S", "SR", "P"}
BYTES = {"AW", "AR", "W", "R"}
ACKS = {"TA", "CA"}


def ideal(k, n, hz):
    if any(type(v) is not int or v <= 0 for v in (k,n,hz)):
        raise ValueError("positive paper lengths and clock required")
    slots = 9 * (k+n+2)
    return slots, Fraction(slots*1000000,hz)


def byte(v):
    return type(v) is int and 0 <= v <= 255


def check(plan, trace):
    if (set(plan) != {"address","index","count","allow_split","hz"}
            or type(plan["address"]) is not int or not 0 <= plan["address"] <= 127
            or not isinstance(plan["index"],list) or not plan["index"]
            or any(not byte(v) for v in plan["index"]) or type(plan["allow_split"]) is not bool):
        raise ValueError("invalid paper plan")
    address, index, n = plan["address"], plan["index"], plan["count"]
    slots, microseconds = ideal(len(index),n,plan["hz"])
    for row in trace:
        if not isinstance(row,(list,tuple)) or len(row) != 2:
            raise ValueError("invalid token")
        tag, val = row
        if (tag not in BOUNDARY | BYTES | ACKS
                or (tag in BOUNDARY and val is not None)
                or (tag in BYTES and not byte(val))
                or (tag in ACKS and type(val) is not bool)):
            raise ValueError("invalid observation token")

    graph = [("S",None),("AW",2*address),("TA",True)]
    for value in index:
        graph.extend((("W",value),("TA",True)))
    junction = len(graph)
    split = len(trace) > junction and trace[junction][0] == "P"
    graph.extend([("P",None),("S",None)] if split else [("SR",None)])
    graph.extend((("AR",2*address+1),("TA",True)))
    for i in range(n):
        graph.extend((("R",None),("CA",i+1<n)))
    graph.append(("P",None))

    clocks, observed = 0, []
    def report(status, reason, at=None):
        return dict(status=status, reason=reason, at=at,
                    route="split" if split else "combined", validated_slots=clocks,
                    ideal_slots=slots, ideal_us=str(microseconds), observed_data=observed)

    for i, (tag,val) in enumerate(trace):
        if i >= len(graph):
            return report("invalid","tokens-after-stop",i+1)
        if i == junction and split and not plan["allow_split"]:
            return report("invalid","split-not-allowed",i+1)
        wanted, item = graph[i]
        if tag == wanted == "TA" and val is False:
            clocks += 1
            tail = trace[i+1:]
            if not tail:
                return report("prefix","target-nack-stop-unseen",i+1)
            if len(tail) == 1 and tuple(tail[0]) == ("P",None):
                return report("rejected","target-nack",i+1)
            return report("invalid","target-nack-unexpected-continuation",i+2)
        if tag != wanted or (tag != "R" and val != item):
            return report("invalid","expected-"+wanted,i+1)
        if tag == "R":
            observed.append(val)
        clocks += 8 if tag in BYTES else 1 if tag in ACKS else 0
    if len(trace) < len(graph):
        return report("prefix","more-tokens-unseen")
    return report("accepted","contract-complete")


if __name__ == "__main__":
    packet = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    for case in packet["cases"]:
        report = check({**packet["plan"],**case.get("overrides",{})},case["trace"])
        print(json.dumps(dict(name=case["name"],**report),sort_keys=True))
