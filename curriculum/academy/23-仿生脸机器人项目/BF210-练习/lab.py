"""Frozen semantic dictionary and fixed offline replay; no I/O except local JSON."""
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path

VERSION = "bf210-v1"
LOCK = "d62f2b1399257e3f3195c5dcafacdb22123c5ec04618a2be97661d97983d1ab3"


def unique_object(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError(f"duplicate field {name}")
        result[name] = value
    return result


def digest(doc):
    payload = json.dumps(doc, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                         allow_nan=False).encode("utf-8")
    return sha256(payload).hexdigest()


def load(text):
    doc = json.loads(text, object_pairs_hook=unique_object)
    if not isinstance(doc, dict) or set(doc) != {"schema", "version", "poses", "phones", "fallback"}:
        raise ValueError("invalid top-level fields")
    if type(doc["schema"]) is not int or doc["schema"] != 1 or doc["version"] != VERSION:
        raise ValueError("unknown version")
    poses, phones, fallback = (doc[k] for k in ("poses", "phones", "fallback"))
    if not isinstance(poses, dict) or not isinstance(phones, dict) or "neutral" not in poses or not phones:
        raise ValueError("missing poses or phones")
    if any(not name or not isinstance(v, list) or len(v) != 2 or
           any(type(x) is not int or not 0 <= x <= 9 for x in v)
           for name, v in poses.items()):
        raise ValueError("invalid pose")
    if any(not name or not isinstance(v, str) or v not in poses or v == "neutral"
           for name, v in phones.items()):
        raise ValueError("invalid phone target")
    if fallback != {"unknown_phone": "neutral", "marked_silence": "neutral",
                    "boundary_conflict": None, "no_event": None}:
        raise ValueError("invalid fallback contract")
    actual = digest(doc)
    if actual != LOCK:
        raise ValueError("unfrozen contents")
    return doc


@dataclass(frozen=True)
class Event:
    kind: str
    token: str | None
    start: int
    end: int

    def __post_init__(self):
        if type(self.start) is not int or type(self.end) is not int or self.end <= self.start:
            raise ValueError("invalid span")
        if not ((self.kind == "phone" and isinstance(self.token, str) and self.token) or
                (self.kind == "silence" and self.token is None)):
            raise ValueError("invalid event meaning")


def resolve(doc, events, t):
    current = [e for e in events if e.start <= t < e.end]
    if len(current) > 1:
        reason = "boundary_conflict"
    elif not current:
        reason = "no_event"
    elif current[0].kind == "silence":
        reason = "marked_silence"
    else:
        pose_id = doc["phones"].get(current[0].token)
        if pose_id is not None:
            return "known_phone", pose_id, doc["poses"][pose_id][:]
        reason = "unknown_phone"
    pose_id = doc["fallback"][reason]
    return reason, pose_id, doc["poses"][pose_id][:] if pose_id is not None else None


EVENTS = (
    Event("phone", "open_a", 0, 20),
    Event("phone", "unknown_x", 20, 30),
    Event("silence", None, 30, 55),
    Event("phone", "seal_b", 50, 70),
    Event("phone", "round_u", 70, 80),
)
POINTS = (-1, 0, 19, 20, 30, 49, 50, 54, 55, 69, 70, 80)
EXPECTED = (
    ("no_event", None, None),
    ("known_phone", "open", [7, 1]),
    ("known_phone", "open", [7, 1]),
    ("unknown_phone", "neutral", [3, 2]),
    ("marked_silence", "neutral", [3, 2]),
    ("marked_silence", "neutral", [3, 2]),
    ("boundary_conflict", None, None),
    ("boundary_conflict", None, None),
    ("known_phone", "closed", [0, 2]),
    ("known_phone", "closed", [0, 2]),
    ("known_phone", "round", [4, 6]),
    ("no_event", None, None),
)


def audit(config):
    doc = load(config)
    assert load(json.dumps(doc, indent=4, sort_keys=True)) == doc
    returned = resolve(doc, EVENTS, 0)[2]
    returned[0] = -1
    assert resolve(doc, EVENTS, 0)[2] == [7, 1]
    assert tuple(resolve(doc, EVENTS, t) for t in POINTS) == EXPECTED
    assert tuple(resolve(doc, EVENTS[::-1], t) for t in POINTS) == EXPECTED
    assert resolve(doc, (Event("phone", "seal_m", 0, 1),), 0) == resolve(
        doc, (Event("phone", "seal_b", 0, 1),), 0)
    for invalid in (("phone", "", 0, 1), ("silence", "unwanted", 0, 1),
                    ("phone", "open_a", 1, 1), ("pause", None, 0, 1)):
        try:
            Event(*invalid)
        except ValueError:
            continue
        raise AssertionError("invalid event accepted")
    for broken, expected in (
        (config.replace('"round_u": "round"', '"round_u": "lost"'), "invalid phone target"),
        (config.replace("[7, 1]", "[10, 1]"), "invalid pose"),
        (config.replace("[7, 1]", "[8, 1]"), "unfrozen contents"),
        (config.replace('"boundary_conflict": null', '"boundary_conflict": "closed"'), "invalid fallback contract"),
        (config.replace('"schema": 1', '"schema": 1, "schema": 1'), "duplicate field schema"),
        (config.replace("bf210-v1", "bf210-next"), "unknown version"),
    ):
        try:
            load(broken)
        except ValueError as error:
            assert str(error) == expected, error
        else:
            raise AssertionError("invalid config accepted")
    return doc


if __name__ == "__main__":
    doc = audit(Path(__file__).with_name("dictionary.json").read_text(encoding="utf-8"))
    print(VERSION, LOCK)
    for t in POINTS:
        print(t, *resolve(doc, EVENTS, t), sep="\t")
    print("checks passed")
