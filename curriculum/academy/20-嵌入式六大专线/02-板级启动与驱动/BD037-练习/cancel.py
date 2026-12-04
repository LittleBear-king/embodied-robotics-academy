"""A fixed audit of paper obligations; no threads, files, device or I/O."""

NAMES = "OWV"


def replay(run, events):
    active = set(NAMES)
    cancelled = published = violation = False
    for scope, event in events:
        if scope != run:
            continue
        if event == "K":
            cancelled = True
        elif event == "P":
            if cancelled or "W" not in active or published:
                violation = True
            else:
                published = True
        elif event in tuple(NAMES):
            if event in active:
                active.remove(event)
            else:
                violation = True
        else:
            raise ValueError("invalid classroom event")
    return cancelled, tuple(name for name in NAMES if name in active), published, violation
