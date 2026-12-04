"""Pure paper event semantics; no device, platform, timer or handler APIs."""


def deliver(order, retain):
    if len(order) != 4 or set(order) != set("RGEC") or type(retain) is not bool:
        raise ValueError("invalid classroom event sequence")
    receiver = gate = waiting = delivered = False
    for name in order:
        if name == "R":
            receiver = True
        elif name == "G":
            gate = True
        elif name == "C":
            waiting = False
        else:
            waiting = retain or (receiver and gate)
        if waiting and receiver and gate:
            delivered, waiting = True, False
    return delivered
