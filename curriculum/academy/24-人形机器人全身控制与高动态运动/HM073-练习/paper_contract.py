"""Finite contracts about static classroom paper labels."""
from itertools import product

KEYS = ("p","s","i","b","t")
BASE = ((("p",),"s"), (("s","i"),"t"))
AID = BASE + ((("p","b"),"i"),)
FULL = BASE + ((("p",),"i"),)
MODELS = tuple(frozenset(k for k,on in zip(KEYS,bits) if on)
               for bits in product((False,True),repeat=len(KEYS)))


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def rows(rules, seen_true, seen_false):
    return tuple(w for w in MODELS if seen_true <= w and not seen_false & w
                 and all(not set(left) <= w or right in w for left,right in rules))


def via_worlds(rules, seen_true, seen_false, target):
    worlds = rows(rules,seen_true,seen_false)
    if not worlds:
        return "conflict"
    flags = {target in w for w in worlds}
    return {frozenset((True,)): "proved", frozenset((False,)): "refuted",
            frozenset((True,False)): "unknown"}[frozenset(flags)]


def closure(rules, observed):
    true = set(observed)
    while True:
        additions = {right for left,right in rules if all(x in true for x in left)}
        updated = true | additions
        if updated == true:
            return frozenset(true)
        true = updated


def via_closure(rules, seen_true, seen_false, target):
    least = closure(rules,seen_true)
    if least & seen_false:
        return "conflict"
    if target in least:
        return "proved"
    if closure(rules,seen_true | {target}) & seen_false:
        return "refuted"
    return "unknown"


def report(rules, positive, negative):
    accepted = rows(rules,frozenset(),frozenset())
    relevant = rows(rules,frozenset(positive),frozenset(negative))
    bad = [w for w in relevant if "t" not in w]
    return len(accepted),len(relevant),len(bad)


def main():
    counts = (report(BASE,"p",""),report(AID,"p",""),report(AID,"pb",""),
              report(FULL,"p",""),report(BASE,"p","p"))
    require(counts == ((20,6,2),(18,4,1),(18,1,0),(16,2,0),(20,0,0)),
            "paper counts with separate nonvacuity")
    require(frozenset("ps") in rows(BASE,frozenset("p"),frozenset("t")),
            "concrete bridge counterexample")
    for yes,no,target,expected in (("p","","t","unknown"),("pi","","t","proved"),
                                   ("pi","t","t","conflict"),("p","t","i","refuted")):
        require(via_worlds(BASE,frozenset(yes),frozenset(no),target) == expected,
                "fixed observation")
    cases = 0
    for rules in (BASE,AID,FULL):
        for marks in product((None,False,True),repeat=len(KEYS)):
            yes = frozenset(k for k,m in zip(KEYS,marks) if m is True)
            no = frozenset(k for k,m in zip(KEYS,marks) if m is False)
            require(via_worlds(rules,yes,no,"t") == via_closure(rules,yes,no,"t"),
                    ("paper query",rules,marks))
            cases += 1
    print("PAPER base=20/6/2 aided_p=18/4/1 aided_pb=18/1/0 full=16/2/0 empty_domain=20/0/0")
    print(f"PASS partial_observation_cases={cases} independent_routes=2")


if __name__ == "__main__":
    main()
