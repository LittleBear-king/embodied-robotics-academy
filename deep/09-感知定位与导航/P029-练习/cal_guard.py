"""Validate a synthetic calibration bundle. No external data, camera, or IO."""
from copy import deepcopy
from hashlib import sha256
import json
import math
import unittest

KEYS = {
    "optics": ("unit", "lens", "resolution", "mirror", "transform_order"),
    "mount": ("mount_rev", "parent", "child"),
    "timing": ("session", "time_domain", "stamp_event"),
}
OBS = {
    "optics": dict(unit="C-paper", lens="L-fixed-1", resolution=[640, 480],
                   mirror=False, transform_order="raw-v1"),
    "mount": dict(mount_rev="bracket-A", parent="body", child="camera_optical"),
    "timing": dict(session="boot-paper-01", time_domain="capture_counter",
                   stamp_event="exposure_midpoint"),
    "tick_us": 1_500_000,
}
BASE = {
    "schema": 1,
    "asset": "paper-cal-001",
    "applies_to": {k: deepcopy(OBS[k]) for k in KEYS},
    "use_window_us": [1_000_000, 2_000_000],
    "parameters": {
        "focal_px": [520, 521],
        "principal_px": [319.5, 239.5],
        "capture_offset_us": 12_000,
    },
}


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def unique(pairs):
    data = {}
    for k, v in pairs:
        if k in data:
            raise ValueError("repeated field")
        data[k] = v
    return data


def forbidden_num(_):
    raise ValueError("nonfinite JSON constant")


def equal_strict(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is list:
        return len(a) == len(b) and all(equal_strict(x, y) for x, y in zip(a, b))
    return a == b


def finite_pair(x):
    return (type(x) is list and len(x) == 2 and
            all(type(v) in (int, float) and -1e6 < v < 1e6 and math.isfinite(v) for v in x))


def valid_metadata(group, k, value):
    if group == "optics" and k == "mirror":
        return type(value) is bool
    if group == "optics" and k == "resolution":
        return (type(value) is list and len(value) == 2 and
                all(type(v) is int and 0 < v <= 100_000 for v in value))
    return type(value) is str and bool(value) and len(value) <= 80


def gate(blob, pinned_digest, obs):
    if type(blob) is not bytes or len(blob) > 10_000 or sha256(blob).hexdigest() != pinned_digest:
        return "KEY_OR_BYTES_MISMATCH", (), None
    try:
        x = json.loads(blob.decode(), object_pairs_hook=unique, parse_constant=forbidden_num)
        if type(x) is not dict or set(x) != set(BASE):
            raise ValueError("unexpected fields")
        if type(x["schema"]) is not int or x["schema"] != 1 or type(x["asset"]) is not str or not x["asset"]:
            raise ValueError("unknown envelope")
        lo, hi = x["use_window_us"]
        if not (type(lo) is int and type(hi) is int and 0 <= lo < hi <= 10**12):
            raise ValueError("invalid interval")
        parts = x["parameters"]
        if not (type(parts) is dict and set(parts) == set(BASE["parameters"])
                and finite_pair(parts["focal_px"]) and min(parts["focal_px"]) > 0
                and finite_pair(parts["principal_px"])
                and type(parts["capture_offset_us"]) is int
                and abs(parts["capture_offset_us"]) <= 10**6):
            raise ValueError("invalid parameters")
        applicable = x["applies_to"]
        if type(applicable) is not dict or set(applicable) != set(KEYS):
            raise ValueError("invalid condition groups")
        for group, names in KEYS.items():
            a = applicable[group]
            if type(a) is not dict or set(a) != set(names):
                raise ValueError("invalid condition fields")
            if not all(valid_metadata(group, k, a[k]) for k in names):
                raise ValueError("invalid condition types")
    except (ValueError, TypeError, OverflowError, RecursionError):
        return "BAD_DOCUMENT", (), None

    notes = []
    for group, names in KEYS.items():
        o = obs.get(group)
        for k in names:
            expected = applicable[group][k]
            value = o.get(k) if type(o) is dict else None
            if not valid_metadata(group, k, value):
                notes.append(f"unknown:{group}.{k}")
            elif not equal_strict(expected, value):
                notes.append(f"mismatch:{group}.{k}")
    tick = obs.get("tick_us")
    if type(tick) is not int or tick < 0:
        notes.append("unknown:tick_us")
    elif not lo <= tick < hi:
        notes.append("outside:tick_us")
    return ("BLOCK", tuple(notes), None) if notes else ("MATCH", (), parts)


BLOB = encode(BASE)
PIN = sha256(BLOB).hexdigest()


def changed(group, key, val):
    o = deepcopy(OBS)
    o[group][key] = val
    return o


class EvidenceTest(unittest.TestCase):
    def test_optics(self):
        for field, value in (("lens", "L-fixed-2"), ("mirror", True),
                             ("resolution", [320, 240]), ("transform_order", "flip-then-crop")):
            self.assertEqual(gate(BLOB, PIN, changed("optics", field, value)),
                             ("BLOCK", ("mismatch:optics." + field,), None))

    def test_clock_restart_same_number(self):
        o = changed("timing", "session", "boot-paper-02")
        self.assertEqual(o["tick_us"], OBS["tick_us"])
        self.assertEqual(gate(BLOB, PIN, o), ("BLOCK", ("mismatch:timing.session",), None))

    def test_mount_and_missing_required(self):
        o = changed("mount", "mount_rev", "bracket-B")
        del o["optics"]["lens"]
        self.assertEqual(gate(BLOB, PIN, o),
                         ("BLOCK", ("unknown:optics.lens", "mismatch:mount.mount_rev"), None))
        self.assertEqual(gate(BLOB, PIN, changed("optics", "mirror", 0))[1],
                         ("unknown:optics.mirror",))

    def test_half_open_time_window(self):
        for tick, status in ((999_999, "BLOCK"), (1_000_000, "MATCH"),
                             (1_999_999, "MATCH"), (2_000_000, "BLOCK"), (True, "BLOCK")):
            self.assertEqual(gate(BLOB, PIN, OBS | {"tick_us": tick})[0], status)

    def test_byte_identity_not_applicability(self):
        self.assertEqual(gate(BLOB, PIN, OBS), ("MATCH", (), BASE["parameters"]))
        self.assertEqual(gate(BLOB + b" ", PIN, OBS)[0], "KEY_OR_BYTES_MISMATCH")
        o = changed("timing", "stamp_event", "finished_decoding")
        self.assertEqual(gate(BLOB, PIN, o)[0], "BLOCK")

    def test_resealed_bad_document_rejected(self):
        bad = encode(BASE | {"schema": True})
        self.assertEqual(gate(bad, sha256(bad).hexdigest(), OBS)[0], "BAD_DOCUMENT")
        raw = BLOB[:-1] + b',"schema":1}'
        self.assertEqual(gate(raw, sha256(raw).hexdigest(), OBS)[0], "BAD_DOCUMENT")
        wrong = deepcopy(BASE)
        wrong["parameters"]["focal_px"] = [0, 1]
        raw = encode(wrong)
        self.assertEqual(gate(raw, sha256(raw).hexdigest(), OBS)[0], "BAD_DOCUMENT")


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["--demo"]:
        for name, o in (("baseline", OBS),
                        ("new lens", changed("optics", "lens", "L-fixed-2")),
                        ("mirror", changed("optics", "mirror", True)),
                        ("clock restart", changed("timing", "session", "boot-paper-02"))):
            print(name, gate(BLOB, PIN, o)[:2])
    else:
        unittest.main()
