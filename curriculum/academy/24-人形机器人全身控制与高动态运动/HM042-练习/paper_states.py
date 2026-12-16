from itertools import product
import re

ALPHABET = "vpsb"
ACCEPT = {"R", "C"}
TABLE = {
    "W": dict(zip(ALPHABET, "RXXW")),
    "R": dict(zip(ALPHABET, "RRCR")),
    "C": dict(zip(ALPHABET, "XXXC")),
    "X": dict(zip(ALPHABET, "XXXX")),
}
GRAMMAR = (
    ("W", re.compile(r"b*")),
    ("R", re.compile(r"b*v[vpb]*")),
    ("C", re.compile(r"b*v[vpb]*sb*")),
)


def check(label, got, wanted):
    if got != wanted:
        raise ValueError(f"{label}: {got!r} != {wanted!r}")


def trace(word):
    result = ["W"]
    for a in word:
        result.append(TABLE[result[-1]].get(a, "X"))
    return "".join(result)


def language(word):
    return next((state for state, rule in GRAMMAR if rule.fullmatch(word)), "X")


def words(symbols, limit):
    for n in range(limit + 1):
        yield from ("".join(p) for p in product(symbols, repeat=n))


def reachable(pattern):
    states = {"W"}
    for a in pattern:
        bag = ALPHABET if a == "?" else a
        states = {TABLE[q][s] for q in states for s in bag}
    return states


def brute(pattern):
    bags = (ALPHABET if a == "?" else (a,) for a in pattern)
    return {language("".join(p)) for p in product(*bags)}


def trace_with_mutation(word, mode):
    state = "W"
    for a in word:
        new = TABLE[state][a]
        if mode == "swallow" and new == "X":
            continue
        if mode == "reopen" and state == "C" and a == "v":
            new = "R"
        state = new
    return state


def main():
    fixed = {"bvpbsb":"WWRRRCC", "bpvsb":"WWXXXX", "vvp":"WRRR",
             "vsv":"WRCX", "bbb":"WWWW", "":"W"}
    for w, expected in fixed.items():
        check("paper fixture", trace(w), expected)
    count = 0
    for w in words(ALPHABET, 5):
        expected = "".join(language(w[:i]) for i in range(len(w)+1))
        check("independent prefix rule", trace(w), expected)
        check("explicit blank keeps final state", trace(w+"b")[-1], expected[-1])
        count += 1
    check("all finite words counted", count, 1365)
    patterns = 0
    for p in words(ALPHABET+"?", 3):
        check("independent existential enumerator", reachable(p), brute(p))
        patterns += 1
    check("all finite patterns counted", patterns, 156)
    check("allowed equal gaps", {language("v"+a+a) for a in "ps"}, {"R","X"})
    check("allowed different gaps", {language("v"+a+b) for a,b in product("ps", repeat=2)
                                     if a != b}, {"C","X"})
    check("swallow mutation differs", (trace("pv")[-1], trace_with_mutation("pv","swallow")),
          ("X","R"))
    check("reopen mutation differs", (trace("vsv")[-1], trace_with_mutation("vsv","reopen")),
          ("X","R"))
    check("blank substitution loses possible accept", (reachable("?p"), trace("bp")[-1]),
          ({"R","X"},"X"))
    check("final accept flag cannot reveal the different boundary",
          ((trace("vb")[-1] in ACCEPT, trace("bv")[-1] in ACCEPT),
           (trace("vb").index("R"), trace("bv").index("R"))), ((True,True),(1,2)))
    check("different-pattern legal seal witness even under final refusal", trace("vsp"), "WRCX")
    print("HM042 offline paper card state boundaries PASS")
    print(f"known words={count}; missing-symbol patterns={patterns}; all known prefixes matched")
    print("fixed states, related unknowns, illegal swallowing, reopen and final-only mutation PASS")


if __name__ == "__main__":
    main()
