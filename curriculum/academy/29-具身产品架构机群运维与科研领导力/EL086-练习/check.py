import json
from itertools import product

ALPHABET = "ABC"

def first_scan(word):
    kept = []
    for item in word:
        if item not in ALPHABET:
            raise ValueError("outside fixture")
        if item not in kept:
            kept.append(item)
    return "".join(kept)

def indexed(word):
    if set(word) - set(ALPHABET):
        raise ValueError("outside fixture")
    positions = [(word.index(ch), ch) for ch in ALPHABET if ch in word]
    return "".join(ch for _, ch in sorted(positions))

known = {"": "", "AAA": "A", "BAC": "BAC", "BBA": "BA", "CAC": "CA", "CBA": "CBA"}
for word, expected in known.items():
    if first_scan(word) != expected or indexed(word) != expected:
        raise RuntimeError((word, expected))
    print(json.dumps([word, expected], separators=(",", ":")))
count = 0
for n in range(4):
    for chars in product(ALPHABET, repeat=n):
        word = "".join(chars)
        if first_scan(word) != indexed(word):
            raise RuntimeError(word)
        count += 1
if count != 40:
    raise RuntimeError(count)
print("two routes agree on 40 inputs")
if "".join(sorted(set("BAC"))) == first_scan("BAC"):
    raise RuntimeError("order negative control ineffective")
print("order negative control caught")
for value in ("a", "A ", "D"):
    for method in (first_scan, indexed):
        try:
            method(value)
        except ValueError:
            pass
        else:
            raise RuntimeError(("invalid input accepted", value))
print("invalid tokens rejected")
