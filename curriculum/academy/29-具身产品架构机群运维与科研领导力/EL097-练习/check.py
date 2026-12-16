"""Finite paper-bookmark logic; no external inputs or actions."""
from itertools import product

VERSION = "v1"
DOMAIN = tuple(product(("blue", "red"), ("leaf", "moon")))
POSITIONS = (1, 2, 3)
ROWS = tuple((VERSION, card, pos) for card, pos in product(DOMAIN, POSITIONS))
BASE = ((VERSION, ("blue", "leaf"), 1), (VERSION, ("red", "leaf"), 2),
        (VERSION, ("blue", "moon"), 3))


def equal(actual, expected, label):
    if actual != expected:
        raise ValueError(f"{label}: {actual!r} != {expected!r}")


def scan(items, card):
    return {pos for version, key, pos in items if version == VERSION and key == card}


def by_pos(items, card):
    keys = set(items)
    return {pos for pos in POSITIONS if (VERSION, card, pos) in keys}


def verdict(cards, items, missing=()):
    if not cards:
        raise ValueError("empty domain is not accepted for this exercise")
    examples, unknown = {}, []
    for card in cards:
        if card in missing:
            unknown.append(card)
            continue
        options = scan(items, card)
        if len(options) != 1:
            examples[card] = options
    return ("refuted" if examples else "undetermined" if unknown else "supported"), examples


num = 0
for include in product((False, True), repeat=len(ROWS)):
    catalog = tuple(row for row, selected in zip(ROWS, include) if selected)
    for question in DOMAIN:
        equal(scan(catalog, question), by_pos(catalog, question), f"finite case {num}")
        num += 1

blue_leaf, red_moon = ("blue", "leaf"), ("red", "moon")
equal(verdict(DOMAIN, BASE), ("refuted", {red_moon: set()}), "missing candidate")
complete = BASE + ((VERSION, red_moon, 3),)
equal(verdict(DOMAIN, complete), ("supported", {}), "exhausted complete domain")
equal(verdict(DOMAIN, complete + ((VERSION, blue_leaf, 3),)),
      ("refuted", {blue_leaf: {1, 3}}), "ambiguity")
equal(verdict(DOMAIN, complete + complete[:1]), ("supported", {}), "duplicate same position")
equal(verdict(DOMAIN, complete + (("v0", blue_leaf, 3),)), ("supported", {}), "other edition")
equal(verdict(DOMAIN, complete + ((VERSION, ("blue", "cloud"), 1),)),
      ("supported", {}), "out of scope")
equal(verdict(DOMAIN, BASE, (red_moon,)), ("undetermined", {}), "missing record")
equal(verdict(DOMAIN, BASE + ((VERSION, blue_leaf, 3),), (red_moon,)),
      ("refuted", {blue_leaf: {1, 3}}), "refutation with another record unknown")
try:
    verdict((), BASE)
except ValueError as error:
    equal(str(error), "empty domain is not accepted for this exercise", "empty-domain reason")
else:
    raise ValueError("empty domain was accepted")
print(f"candidate-set comparisons: {num}; fixed-domain, ambiguity, duplicate, version and unknown checks passed")
