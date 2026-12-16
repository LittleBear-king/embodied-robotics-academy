import json
from itertools import product

KEYS = ("red", "green", "blue")
VERSION = "paper-v1"
PINNED = (
    ((0, 0, 0), (-1, -1, "hold")),
    ((1, 1, 0), (0, 0, "mark")),
    ((3, 0, 1), (8, 3, "mark")),
    ((-2, 1, -1), (-9, -3, "hold")),
    ((1, 2, 1), (2, 2, "mark")),
    ((-1, 0, 1), (0, 0, "mark")),
)


def require(ok, tag):
    if not ok:
        raise ValueError(tag)


def reference(card, version=VERSION):
    require(version == VERSION, "contract version")
    require(set(card) == set(KEYS), "input names")
    require(all(type(v) is int and -4 <= v <= 4 for v in card.values()), "input domain")
    a, b, c = (card[k] for k in KEYS)
    subtotal = 2*a - b + 3*c - 1
    if subtotal < -3:
        bounded = -3
    elif subtotal > 3:
        bounded = 3
    else:
        bounded = subtotal
    return subtotal, bounded, "mark" if bounded >= 0 else "hold"


def paper_candidate(coords, fault=None):
    terms = [v*w for v, w in zip(coords, (2, -1, 3))]
    subtotal = sum(terms) - int(fault != "skip_bias")
    bounded = min(max(-3, subtotal), 3)
    label = ("hold", "mark")[bounded > 0 if fault == "strict_edge" else bounded >= 0]
    return subtotal, bounded, label


def denied(card, version, tag):
    try:
        reference(card, version)
    except ValueError as e:
        require(str(e) == tag, "unexpected refusal")
    else:
        raise ValueError("invalid reference input accepted")


def main():
    rows = []
    for coords, want in PINNED:
        card = dict(zip(KEYS, coords))
        got = reference(card)
        require(got == want == paper_candidate(coords), "hand witness")
        require(reference(dict(reversed(list(card.items())))) == want, "name alignment")
        rows.append([coords, got])
    count = 0
    for coords in product(range(-4, 5), repeat=3):
        require(reference(dict(zip(KEYS, coords))) == paper_candidate(coords), "box")
        count += 1
    weak = paper_candidate((3, 0, 1), "skip_bias")
    require(weak[1:] == (3, "mark") and weak[0] != 8, "masked subtotal")
    require(paper_candidate((1, 1, 0), "strict_edge") == (0, 0, "hold"), "label edge")
    denied({"red": 1, "blue": 1}, VERSION, "input names")
    denied(dict(zip(KEYS, (True, 0, 0))), VERSION, "input domain")
    denied(dict(zip(KEYS, (0, 0, 0))), "other", "contract version")
    print(json.dumps({"hand_rows": rows, "box_count": count,
                      "weak_saturation_subtotal": weak[0], "controls": 5},
                     sort_keys=True))


if __name__ == "__main__":
    main()
