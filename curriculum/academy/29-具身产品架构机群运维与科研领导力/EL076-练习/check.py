def trace(role, target, verb, scene, *, grant=True, stop=None):
    if role not in {"owner", "deputy"}:
        return "no-role"
    if target != "song-A":
        return "outside-unit"
    if role == "owner":
        return "owner" if verb in {"record", "correct", "close"} else "outside-action"
    if not grant:
        return "no-grant"
    end = 5 if stop is None else min(5, stop)
    if not 2 <= scene < end:
        return "inactive"
    return "deputy" if verb in {"record", "correct"} else "outside-action"

cases = [
    (("owner", "song-A", "close", 3), {}, "owner"),
    (("deputy", "song-A", "record", 2), {}, "deputy"),
    (("deputy", "song-A", "correct", 4), {}, "deputy"),
    (("deputy", "song-A", "close", 3), {}, "outside-action"),
    (("deputy", "song-B", "record", 3), {}, "outside-unit"),
    (("deputy", "song-A", "record", 5), {}, "inactive"),
    (("deputy", "song-A", "record", 3), {"stop": 3}, "inactive"),
    (("deputy", "song-A", "record", 1), {}, "inactive"),
    (("deputy", "song-A", "record", 3), {"grant": False}, "no-grant"),
    (("helper", "song-A", "correct", 3), {}, "no-role"),
    (("deputy", "song-A", "delegate", 3), {}, "outside-action"),
]
for i, (args, kw, expected) in enumerate(cases, 1):
    result = trace(*args, **kw)
    if result != expected:
        raise RuntimeError((i, result, expected))
    print(i, result)
