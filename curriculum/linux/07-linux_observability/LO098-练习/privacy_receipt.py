import argparse
import itertools
import json


def require(condition, name):
    if not condition:
        raise ValueError(name)


def receipt(now, inventory):
    keys = [row[0] for row in inventory]
    require(len(set(keys)) == len(keys), "duplicate inventory key")
    bins = dict.fromkeys(("blocked", "eligible", "hold", "retain"), 0)
    for _, due, held in inventory:
        if held is True:
            state = "hold"
        elif due is None or held is None:
            state = "blocked"
        elif now >= due:
            state = "eligible"
        else:
            state = "retain"
        bins[state] += 1
    return bins


def share_summary(packet):
    allowed = ("timely", "late", "unknown")
    require(all(k in packet and type(packet[k]) is int and 0 <= packet[k] <= 4
                for k in allowed), "bad public count")
    require(sum(packet[k] for k in allowed) == 4, "wrong paper denominator")
    return {k: packet[k] for k in allowed}


def report():
    data = (("artifact-a", 19, False), ("artifact-b", 20, False),
            ("artifact-c", 21, False), ("artifact-d", 18, True),
            ("artifact-e", None, False), ("artifact-f", 18, None),
            ("artifact-g", None, True))
    expected = {"blocked": 2, "eligible": 2, "hold": 2, "retain": 1}
    require(receipt(20, data) == expected, "paper inventory")
    part = {"timely": 2, "late": 1, "unknown": 1}
    packet = dict(part, note="fiction-marker", nested={"detail": "fiction-marker"})
    pub = share_summary(packet)
    require(pub == part and "fiction-marker" not in json.dumps(pub), "scope")
    require(share_summary(dict(packet, note="another-marker")) == pub, "separation")
    perm = 0
    for rows in itertools.permutations(data):
        require(receipt(20, rows) == expected, "order")
        perm += 1
    grid = 0
    for now, due, held in itertools.product(range(4), (None, *range(4)), (None, False, True)):
        categories = {
            "hold": held is True,
            "blocked": held is not True and (due is None or held is None),
            "eligible": held is False and due is not None and due <= now,
            "retain": held is False and due is not None and due > now,
        }
        require(sum(categories.values()) == 1, "exclusive")
        require(receipt(now, [("grid-item", due, held)]) == categories, "grid mismatch")
        grid += 1
    rejects = (
        (lambda: receipt(20, data + (("artifact-a", 99, False),)), "duplicate inventory key"),
        (lambda: share_summary(dict(packet, timely=True)), "bad public count"),
        (lambda: share_summary(dict(packet, unknown=2)), "wrong paper denominator"),
        (lambda: share_summary({"late": 1, "timely": 3}), "bad public count"),
    )
    for mutate, expected_error in rejects:
        try:
            mutate()
        except ValueError as exc:
            require(str(exc) == expected_error, "wrong rejection")
        else:
            raise ValueError("missing rejection")
    return {"inventory": expected, "public_summary": pub, "permutations": perm,
            "grid": grid, "rejects": len(rejects), "acted": False,
            "real_data": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", action="store_true", required=True)
    parser.parse_args()
    print(json.dumps(report(), sort_keys=True, separators=(",", ":")))
