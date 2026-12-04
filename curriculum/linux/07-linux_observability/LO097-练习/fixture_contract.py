import argparse
import hashlib
import itertools
import json
import re


def require(condition, name):
    if not condition:
        raise ValueError(name)


def manifest(bookings, feed, deadline):
    require(type(deadline) is int and 1 <= deadline <= 99, "deadline")
    require(all(type(k) is str and re.fullmatch("job-[a-z]", k) for k in bookings),
            "plan identifiers")
    require(len(set(bookings)) == len(bookings), "duplicate booking")
    known = {}
    for key, tick in feed:
        require(type(key) is str and key in bookings, "foreign key")
        require(type(tick) is int and 0 <= tick <= 99, "duration")
        require(key not in known or known[key] == tick, "conflicting duration")
        known[key] = tick
    return {"deadline": deadline, "rows": [[k, known.get(k)] for k in sorted(bookings)],
            "schema": "lo097-v1", "unit": "paper-tick"}


def serial(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":")).encode("ascii")


def classify(data):
    out = {"late": 0, "timely": 0, "unknown": 0}
    for _, tick in data["rows"]:
        label = "unknown" if tick is None else "late" if tick > data["deadline"] else "timely"
        out[label] += 1
    return out


def report():
    bookings = ("job-d", "job-b", "job-a", "job-c")
    feed = (("job-c", 6), ("job-a", 0), ("job-b", 5), ("job-c", 6))
    sample = manifest(bookings, feed, 5)
    expected = (b'{"deadline":5,"rows":[["job-a",0],["job-b",5],["job-c",6],'
                b'["job-d",null]],"schema":"lo097-v1","unit":"paper-tick"}')
    require(serial(sample) == expected, "independent bytes")
    count = 0
    for plan in itertools.permutations(bookings):
        for observation in itertools.permutations(feed):
            require(serial(manifest(plan, observation, 5)) == expected, "permutation")
            count += 1
    changed = manifest(bookings, (("job-a", 1), ("job-b", 5), ("job-c", 8)), 5)
    require(classify(sample) == classify(changed), "same summary")
    require(serial(sample) != serial(changed), "different bytes")
    rejects = [
        (bookings, feed + (("job-c", 7),), 5, "conflicting duration"),
        (bookings, feed + (("job-e", 0),), 5, "foreign key"),
        (bookings, feed + (("job-a", False),), 5, "duration"),
        (bookings, feed + (("job-a", -1),), 5, "duration"),
        (bookings + ("job-b",), feed, 5, "duplicate booking"),
        (bookings, feed, True, "deadline"),
        (bookings + ("host-1",), feed, 5, "plan identifiers"),
    ]
    for p, f, d, error in rejects:
        try:
            manifest(p, f, d)
        except ValueError as exc:
            require(str(exc) == error, "wrong rejection")
        else:
            raise ValueError("missing rejection")
    return {"digest": hashlib.sha256(expected).hexdigest(),
            "changed_digest": hashlib.sha256(serial(changed)).hexdigest(),
            "permutations": count, "rejects": len(rejects), "summary": classify(sample)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", action="store_true", required=True)
    parser.parse_args()
    print(json.dumps(report(), sort_keys=True, separators=(",", ":")))
