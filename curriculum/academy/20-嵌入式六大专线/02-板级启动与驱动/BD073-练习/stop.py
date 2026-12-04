"""Pure paper-clock example. No device, scheduler, or wall-clock calls."""

REQUIRED={"ack","quiet","drained"}


def run(deadline, events):
    if type(deadline) is not int or deadline < 0:
        raise ValueError("invalid deadline")
    by_tick={}
    for tick, scope, name in events:
        if type(tick) is not int or tick < 0 or scope not in {"old","current"} or name not in REQUIRED:
            raise ValueError("invalid fictional witness")
        if scope == "current" and tick <= deadline:
            by_tick.setdefault(tick,set()).add(name)
    seen=set()
    for tick in range(deadline+1):
        seen.update(by_tick.get(tick,()))
        if seen == REQUIRED:
            return "confirmed",tick,True
    return "isolated",deadline,False
