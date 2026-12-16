EXPECTED = ("SUN", "INK", "LEAF", "MOON")

def classify(words):
    if len(words) != len(EXPECTED):
        return "COUNT"
    if any(word not in EXPECTED for word in words):
        return "UNKNOWN"
    if len(set(words)) != len(words):
        return "DUP"
    if words == EXPECTED:
        return "OK"
    if words[::-1] == EXPECTED:
        return "REVERSE"
    return "PERMUTE"

cases = (
    (EXPECTED, "OK"),
    (("MOON","LEAF","INK","SUN"), "REVERSE"),
    (("SUN","LEAF","INK","MOON"), "PERMUTE"),
    (("SUN","INK","INK","MOON"), "DUP"),
    (("SUN","INK","DUST","MOON"), "UNKNOWN"),
    (("SUN","INK","MOON"), "COUNT"),
    (("SUN","INK","LEAF","MOON","SUN"), "COUNT"),
    (("INK","LEAF","MOON","SUN"), "PERMUTE"),
    (("SUN","SUN","DUST","MOON"), "UNKNOWN")
)
for i, (words, want) in enumerate(cases, 1):
    got = classify(words)
    if got != want:
        raise SystemExit(f"{i}: got {got}, expected {want}")
    print(f"{i:02d} {got}")
