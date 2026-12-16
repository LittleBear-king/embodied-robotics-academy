"""Two explicit serializations of invented paper exhibition records."""
from hashlib import sha256
import json

CARDS = (("B", 3), ("A", 2))
GOLDEN = b'{"cards":[["A",2],["B",3]],"edition":1}\n'

def build(cards, edition=1):
    if len({name for name, _ in cards}) != len(cards):
        raise ValueError("duplicate card")
    record = {"edition": edition, "cards": sorted(cards)}
    return (json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")

def check(name, got, expected):
    if got != expected:
        raise AssertionError(f"{name}: {got!r} != {expected!r}")
    print(f"{name}: {got}")

one = build(CARDS)
two = build(tuple(reversed(CARDS)))
check("matches independently specified bytes", one == GOLDEN, True)
check("reordering source cards preserves bytes under stated semantics", one == two, True)
check("payload ends in exactly one LF", one.endswith(b"\n") and not one.endswith(b"\n\n"), True)
check("payload digest", sha256(one).hexdigest(), sha256(GOLDEN).hexdigest())
changed_whitespace = one[:-1] + b"\r\n"
check("line endings differ", one != changed_whitespace, True)
check("decoder alone would miss line endings", json.loads(one) == json.loads(changed_whitespace), True)
changed_value = build((("A", 2), ("B", 4)))
check("positive change in source changes bytes", one != changed_value, True)
check("edition is semantic", one != build(CARDS, edition=2), True)
check("same semantic fields, new layout differ", one != json.dumps(json.loads(one), indent=2).encode("utf-8"), True)
check("decoded first card comes from declaration", json.loads(one)["cards"][0], ["A", 2])
try:
    build(CARDS + (("A", 1),))
except ValueError:
    print("duplicate card: rejected")
else:
    raise AssertionError("duplicate identities were silently merged")
