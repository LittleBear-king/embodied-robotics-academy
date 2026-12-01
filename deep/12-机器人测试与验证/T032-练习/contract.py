"""Synthetic JSON interface replay; no devices, network, or control outputs."""
import json
import sys
import unittest

LIMIT = 20_000
TICK_MAX = 2**53 - 1
KEYS = {"schema", "clock", "unit", "origin", "stamp", "received"}


def classify(stamp, received):
    if type(stamp) is not int or type(received) is not int:
        raise ValueError("integer ticks required")
    if not (0 <= stamp <= TICK_MAX and 0 <= received <= TICK_MAX):
        raise ValueError("tick outside declared range")
    age = received - stamp
    return "FUTURE" if age < 0 else "FRESH" if age <= LIMIT else "STALE"


def pack(stamp, received):
    classify(stamp, received)
    return json.dumps({"schema": 1, "clock": "virtual", "unit": "us",
                       "origin": "run-A", "stamp": stamp, "received": received},
                      sort_keys=True, separators=(",", ":"))


def unique_object(items):
    data = {}
    for key, value in items:
        if key in data:
            raise ValueError("duplicate field")
        data[key] = value
    return data


def unpack(payload):
    data = json.loads(payload, object_pairs_hook=unique_object)
    if type(data) is not dict or data.keys() != KEYS:
        raise ValueError("unexpected field set")
    if (type(data["schema"]) is not int or data["schema"] != 1
        or data["unit"] != "us" or data["clock"] != "virtual"
        or data["origin"] != "run-A"):
        raise ValueError("unsupported metadata")
    stamp, received = data["stamp"], data["received"]
    classify(stamp, received)
    return stamp, received


def through_wire(payload):
    return classify(*unpack(payload))


def lossy_legacy(payload):
    stamp, received = unpack(payload)
    age_ms = received // 1000 - stamp // 1000
    return "FUTURE" if age_ms < 0 else "FRESH" if age_ms <= LIMIT // 1000 else "STALE"


class CourseTests(unittest.TestCase):
    def test_minimal_interface_counterexample(self):
        early, late = 1_000_499, 1_020_500
        payload = pack(early, late)
        self.assertEqual(classify(early, late), "STALE")
        self.assertEqual(through_wire(payload), "STALE")
        self.assertEqual(lossy_legacy(payload), "FRESH")

    def test_freshness_boundaries(self):
        stamp = 2_000_120
        for age, expected in ((-1, "FUTURE"), (0, "FRESH"), (19_999, "FRESH"),
                              (20_000, "FRESH"), (20_001, "STALE")):
            self.assertEqual(through_wire(pack(stamp, stamp + age)), expected)

    def test_shift_invariance_fails_in_legacy(self):
        x, y = 1_000_499, 1_020_500
        self.assertEqual(lossy_legacy(pack(x, y)), "FRESH")
        self.assertEqual(lossy_legacy(pack(x + 500, y + 500)), "STALE")
        for shift in range(1000):
            self.assertEqual(through_wire(pack(x + shift, y + shift)), "STALE")

    def test_submillisecond_future_not_erased(self):
        payload = pack(1_000_499, 1_000_498)
        self.assertEqual(through_wire(payload), "FUTURE")
        self.assertEqual(lossy_legacy(payload), "FRESH")

    def test_lossless_semantics_not_bytes(self):
        payload = pack(1_000_100, 1_020_100)
        variant = json.dumps(json.loads(payload), indent=2, sort_keys=False)
        self.assertNotEqual(payload, variant)
        self.assertEqual(unpack(payload), unpack(variant))
        self.assertEqual(through_wire(payload), "FRESH")
        self.assertEqual(unpack(pack(TICK_MAX - 1, TICK_MAX)), (TICK_MAX - 1, TICK_MAX))

    def test_invalid_or_unknown_not_fresh(self):
        good = json.loads(pack(1_000_000, 1_020_000))
        for field, value in (("stamp", True), ("stamp", "1000000"), ("stamp", 1.0),
                             ("stamp", -1), ("stamp", TICK_MAX + 1), ("stamp", float("nan")),
                             ("origin", "run-B"), ("clock", "wall"), ("schema", True),
                             ("schema", 2), ("unit", "ms")):
            with self.subTest(field=field, value=value):
                with self.assertRaises(ValueError):
                    through_wire(json.dumps(good | {field: value}))
        with self.assertRaises(ValueError):
            through_wire(pack(1, 2)[:-1] + ',"stamp":1}')
        del good["clock"]
        with self.assertRaises(ValueError):
            through_wire(json.dumps(good))


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    elif not sys.argv[1:]:
        print("SYNTHETIC REPLAY: model / lossy legacy / fixed exact contract")
        for s, r in ((1_000_499, 1_020_499), (1_000_499, 1_020_500),
                     (1_000_999, 1_021_000), (1_000_499, 1_000_498)):
            packet = pack(s, r)
            print(r-s, classify(s, r), lossy_legacy(packet), through_wire(packet))
    else:
        raise SystemExit("use no arguments or --test")
