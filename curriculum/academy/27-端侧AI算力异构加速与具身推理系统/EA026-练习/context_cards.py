import json

A0 = ("a", 1, 7)
A1 = ("a", 2, 7)
B = ("b", 1, 7)
FIXTURE = (
    ("submit", A0, "submitted"), ("submit", B, "submitted"),
    ("read", A0, "not_ready"), ("visible", B, "recorded"),
    ("read", B, "not_ready"), ("complete", A0, "recorded"),
    ("read", A0, "not_ready"), ("complete", B, "recorded"),
    ("complete", B, "duplicate"), ("read", B, "read"),
    ("cancel", A0, "canceled"), ("submit", A1, "submitted"),
    ("visible", A0, "stale"), ("complete", A0, "stale"),
    ("read", A1, "not_ready"), ("visible", A1, "recorded"),
    ("read", A1, "not_ready"), ("complete", A1, "recorded"),
    ("read", A1, "read"), ("read", A1, "terminal"),
    ("visible", B, "terminal"),
)


def require(ok, tag):
    if not ok:
        raise ValueError(tag)


def handle(active, event, key):
    lane, epoch, _ = key
    cell = active.get(lane)
    if event == "submit":
        if cell is not None and not (cell["end"] and epoch > cell["key"][1]):
            return "busy_or_old"
        active[lane] = {"key": key, "flags": set(), "end": None}
        return "submitted"
    if cell is None or cell["key"] != key:
        return "stale"
    if cell["end"]:
        return "terminal"
    if event in {"complete", "visible"}:
        if event in cell["flags"]:
            return "duplicate"
        cell["flags"].add(event)
        return "recorded"
    if event == "read":
        if cell["flags"] != {"complete", "visible"}:
            return "not_ready"
        cell["end"] = "read"
        return "read"
    if event == "cancel":
        cell["end"] = "canceled"
        return "canceled"
    raise ValueError("unknown fixture event")


def main():
    active = {}
    emitted = []
    for event, key, expected in FIXTURE:
        actual = handle(active, event, key)
        require(actual == expected, "mismatch: " + event)
        if actual == "read":
            emitted.append(key)
    require(emitted == [B, A1], "delivery order")
    require(handle(active, "submit", A0) == "busy_or_old", "generation")
    separate = {}
    require(handle(separate, "submit", A0) == "submitted", "first")
    require(handle(separate, "submit", A1) == "busy_or_old", "active lease")
    require(handle(separate, "complete", ("a", 1, 8)) == "stale", "ticket")
    require(handle(separate, "cancel", A0) == "canceled", "cancel")
    require(handle(separate, "visible", A0) == "terminal", "late canceled")
    require(handle(separate, "read", A0) == "terminal", "cannot emit canceled")
    print(json.dumps({"events": len(FIXTURE), "emitted": emitted,
                      "stale": sum(w == "stale" for _,_,w in FIXTURE),
                      "early": sum(w == "not_ready" for _,_,w in FIXTURE)},
                     sort_keys=True))


if __name__ == "__main__":
    main()
