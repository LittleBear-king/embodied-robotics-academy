from fractions import Fraction as F

def classify(value, unit, revision):
    if revision != "card-v2":
        return "wrong-version"
    if unit == "half":
        value = F(value, 2)
    elif unit == "cell":
        value = F(value)
    else:
        return "unknown-unit"
    if not 0 <= value <= 4:
        return "outside-domain"
    return "left" if value < 2 else "right"

cases = [
    ((0, "cell", "card-v2"), "left"),
    ((3, "half", "card-v2"), "left"),
    ((4, "half", "card-v2"), "right"),
    ((2, "cell", "card-v2"), "right"),
    ((4, "cell", "card-v2"), "right"),
    ((9, "half", "card-v2"), "outside-domain"),
    ((4, "line", "card-v2"), "unknown-unit"),
    ((3, "half", "card-v1"), "wrong-version"),
    ((-1, "half", "card-v2"), "outside-domain"),
]
for i, (args, expected) in enumerate(cases, 1):
    got = classify(*args)
    if got != expected:
        raise RuntimeError((i, args, got, expected))
    print(i, got)

packet = ("card-v2", "half", 3, "left")
version, scale, mark, hand_expected = packet
if classify(mark, scale, version) != hand_expected:
    raise RuntimeError("handover witness mismatch")
if classify(mark, "cell", version) == hand_expected:
    raise RuntimeError("non-discriminating unit witness")
print("unit substitution caught")
