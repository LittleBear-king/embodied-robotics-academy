"""WM040: fictional paper-card evidence ledger, no external reads."""
from itertools import product

STATES = ("none", "yes", "no")
VALS = {"none": {False,True}, "yes": {True}, "no": {False}}
NAMES = {frozenset(): "conflict", frozenset({True}): "supported",
         frozenset({False}): "refuted", frozenset({False,True}): "unknown"}

def gate(keys):
    identified, interval, visible = keys
    return identified and interval and visible

def bit_result(visual, record_a, keys_a, record_b, keys_b):
    # visual deliberately is not a contact statement; its own ledger stands alone.
    selected = [v for v,k in ((record_a,keys_a),(record_b,keys_b)) if gate(k)]
    positive = "yes" in selected
    negative = "no" in selected
    return ("conflict" if negative else "supported") if positive else ("refuted" if negative else "unknown")

def world_result(visual, record_a, keys_a, record_b, keys_b):
    worlds = [x for x in (False,True)
              if (False in keys_a or x in VALS[record_a])
              and (False in keys_b or x in VALS[record_b])]
    return NAMES[frozenset(worlds)]

def require(ok):
    if not ok:
        raise RuntimeError("WM040 invariant failed")

def main():
    good = (True,True,True)
    lost = (True,True,False)
    n = 0
    for v,a,b in product(STATES,repeat=3):
        for flags in product((False,True),repeat=6):
            ka,kb=flags[:3],flags[3:]
            actual=bit_result(v,a,ka,b,kb)
            require(actual==world_result(v,a,ka,b,kb))
            require(actual==bit_result("none",a,ka,b,kb))
            n+=1
    require(bit_result("yes","none",good,"none",good)=="unknown")
    require(bit_result("no","yes",good,"none",lost)=="supported")
    require(bit_result("none","yes",good,"no",good)=="conflict")
    require(bit_result("none","yes",good,"no",lost)=="supported")
    require(bit_result("none","none",good,"no",lost)=="unknown")
    print("four-state truth table cases:",n)
    print("visual match + missing ledgers: unknown")
    print("matched opposite witnesses: conflict")
    print("negative outside coverage: unknown")

if __name__=="__main__":
    main()
