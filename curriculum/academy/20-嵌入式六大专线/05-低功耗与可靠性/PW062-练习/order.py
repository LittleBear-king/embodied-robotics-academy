"""Synthetic paper colour ledger, not a storage or recovery implementation."""
from itertools import product
from collections import Counter

TICKETS = ("A", "B")
PHASES = ("intent", "draft", "seal")
EVENTS = tuple(product(TICKETS, PHASES))

def scan(events):
    next_position = dict.fromkeys(TICKETS, 0)
    current = "base"
    trail = []
    for ticket, phase in events:
        idx = next_position[ticket]
        if idx < len(PHASES) and PHASES[idx] == phase:
            next_position[ticket] += 1
            if phase == "seal":
                current = ticket
            trail.append(("accepted", current))
        else:
            trail.append(("wrong-order", current))
    return current, trail

def independent(events):
    evidence = Counter()
    history = []
    visible = []
    for seq, (ticket, kind) in enumerate(events):
        predecessors = {"intent":(), "draft":("intent",), "seal":("intent","draft")}[kind]
        admissible = not evidence[(ticket,kind)] and all(
            evidence[(ticket, p)] for p in predecessors)
        if admissible:
            evidence[(ticket,kind)] += 1
            if kind == "seal":
                visible.append((seq,ticket))
        history.append(("accepted" if admissible else "wrong-order",
                        max(visible, default=(-1,"base"))[1]))
    return max(visible, default=(-1,"base"))[1], history

def verify(flag, case):
    if not flag:
        raise ValueError(case)

def main():
    a,b,c = (("A",phase) for phase in PHASES)
    x,y,z = (("B",phase) for phase in PHASES)
    anchors = (
        ((), "base", []),
        ((a,), "base", [("accepted","base")]),
        ((a,b), "base", [("accepted","base")]*2),
        ((a,b,c), "A", [("accepted","base")]*2+[("accepted","A")]),
        ((z,a,b,z), "base", [("wrong-order","base"),("accepted","base"),
                            ("accepted","base"),("wrong-order","base")]),
        ((a,c,b,c,c), "A", [("accepted","base"),("wrong-order","base"),
                              ("accepted","base"),("accepted","A"),("wrong-order","A")]),
        ((a,x,y,z,b,c), "A", [("accepted","base")]*3+[("accepted","B")]*2+[("accepted","A")]),
        ((a,b,c,x,y), "A", [("accepted","base")]*2+[("accepted","A")]*3),
    )
    for events,head,trail in anchors:
        verify(scan(events)==independent(events)==(head,trail), ("anchor",events))
    cases=0
    for size in range(7):
        for events in product(EVENTS, repeat=size):
            result=scan(events)
            verify(result==independent(events), ("oracle",events))
            if events:
                prev=scan(events[:-1])
                verify(prev[1]==result[1][:-1], ("prefix",events))
                if events[-1][1]!="seal" or result[1][-1][0]!="accepted":
                    verify(prev[0]==result[0], ("visibility",events))
            cases+=1
    print(f"anchors={len(anchors)} traces={cases} prefix=stable")
    print("interleaved",scan(anchors[6][0]))
if __name__ == "__main__":
    main()
