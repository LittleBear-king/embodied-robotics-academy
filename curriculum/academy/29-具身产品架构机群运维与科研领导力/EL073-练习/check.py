def disposition(*, role="chair", sheet="B", start=2, stop=4,
                at=2, losses=(0, 3, 2), cap=3, withdraw=False):
    if sheet != "B" or role != "chair":
        return "not-authorized"
    if not 2 <= start < stop <= 4:
        return "scope-mismatch"
    if not start <= at < stop or withdraw:
        return "inactive"
    if any(x is None for x in losses) or len(losses) != 3:
        return "unresolved"
    if max(losses) > cap:
        return "beyond-cap"
    return "eligible"

cases = [
    ({}, "eligible"), ({"role": "scorer"}, "not-authorized"),
    ({"sheet": "A"}, "not-authorized"), ({"stop": 5}, "scope-mismatch"),
    ({"at": 4}, "inactive"), ({"withdraw": True}, "inactive"),
    ({"losses": (0, None, 2)}, "unresolved"),
    ({"losses": (0, 4, 2)}, "beyond-cap"),
    ({"losses": (0, 3)}, "unresolved"), ({"at": 3}, "eligible"),
]
for i, (args, expected) in enumerate(cases, 1):
    actual = disposition(**args)
    if actual != expected:
        raise RuntimeError((i, actual, expected))
    print(i, actual)
