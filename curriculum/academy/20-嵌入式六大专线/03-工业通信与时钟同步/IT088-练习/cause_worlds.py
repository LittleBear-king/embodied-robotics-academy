from itertools import product, combinations

KEYS = ("queue", "pause", "slow", "blind", "load")
# One synthetic opportunity; symptom is absence of a visible in-time receipt.
def infer(evidence):
    worlds = []
    for q, p, s, b, load in product((False, True), repeat=5):
        if load and not (q and p):
            continue
        late = (q and p) or s
        facts = dict(zip(KEYS + ("late", "blank"), (q,p,s,b,load,late,late or b)))
        if any(v is not None and facts[k] != v for k,v in evidence.items()):
            continue
        paths = frozenset(n for n,on in (("joint", q and p), ("slow",s), ("blind",b)) if on)
        worlds.append((paths, late, load))
    answers = {w[0] for w in worlds}
    if not answers:
        return "CONFLICT", frozenset(), 0
    if answers == {frozenset()}:
        return "NO_SYMPTOM", frozenset(answers), len(worlds)
    if len(answers) != 1:
        return "INSUFFICIENT", frozenset(answers), len(worlds)
    return ("ONE_PATH" if len(next(iter(answers))) == 1 else "MULTI_PATH",
            frozenset(answers), len(worlds))

def check(a,b):
    if a != b:
        raise AssertionError((a,b))

# Independent construction by solving for each proposed explanation set.
def oracle(e):
    count = 0
    options = set()
    names = ("joint","slow","blind")
    for size in range(4):
        for path in combinations(names,size):
            chosen = set(path)
            qps = [(1,1)] if "joint" in chosen else [(0,0),(0,1),(1,0)]
            for q,p in qps:
                for load in range(1+int(q and p)):
                    values = {"queue":q, "pause":p, "slow":"slow" in chosen,
                              "blind":"blind" in chosen, "load":load,
                              "late":bool(chosen.intersection(("joint","slow"))), "blank":bool(chosen)}
                    if all(v is None or values[k] == v for k,v in e.items()):
                        count += 1
                        options.add(frozenset(chosen))
    return frozenset(options), count

def main():
    base = dict(queue=True,pause=True,slow=False,blind=False,blank=True)
    cases = [
        (base, "ONE_PATH", 2),
        ({**base,"load":True}, "ONE_PATH", 1),
        ({**base,"slow":True}, "MULTI_PATH", 2),
        ({**base,"blind":True}, "MULTI_PATH", 2),
        (dict(blank=True), "INSUFFICIENT", 17),
        (dict(blank=True,late=False), "ONE_PATH", 3),
        (dict(blank=True,late=True), "INSUFFICIENT", 14),
        ({**base,"pause":False}, "CONFLICT", 0),
        (dict(queue=False,pause=True,slow=False,blind=False,blank=False), "NO_SYMPTOM", 1),
        (dict(blank=False,load=True), "CONFLICT", 0),
        (dict(blank=True,queue=True,pause=None,slow=False,blind=False), "ONE_PATH", 2),
        ({**base,"slow":None}, "INSUFFICIENT", 4),
    ]
    for evidence, label, n in cases:
        answer, paths, count = infer(evidence)
        check((answer,count), (label,n))
        check((paths,count), oracle(evidence))
    n=0
    for vals in product((None,False,True), repeat=7):
        e=dict(zip(KEYS+("late","blank"),vals))
        check(infer(e)[1:],oracle(e))
        n+=1
    print(f"SYNTHETIC ONLY PASS: {len(cases)} fixed classifications; {n} independent explanation contrasts")
    print("joint-only known; joint+slow known; blank-only insufficient; blank+not-late blind-only")

if __name__ == "__main__":
    main()
