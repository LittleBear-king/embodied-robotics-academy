"""Educational integer voltage cards, no device or power operations."""
from itertools import product

MENU = (None, (0,0), (1,2), (2,3), (3,3), (3,4), (4,5))
MINIMA = (3, 4, 2)  # paper-only append, seal, inspect

def stage(tape, minimum):
    outside = [i for i, bounds in enumerate(tape)
               if bounds is not None and bounds[1] < minimum]
    uncertain = [i for i, bounds in enumerate(tape)
                 if bounds is None or bounds[0] < minimum <= bounds[1]]
    return ("outside" if outside else "uncertain" if uncertain else "covered",
            outside, uncertain)

def reference(tape, minimum):
    # An unknown cell permits both logical outcomes, not a numeric substitution.
    choices = [set(x >= minimum for x in range(b[0], b[1]+1))
               if b is not None else {False, True} for b in tape]
    joint = {all(world) for world in product(*choices)}
    return ({frozenset((True,)):"covered", frozenset((False,)):"outside",
             frozenset((False,True)):"uncertain"}[frozenset(joint)],
            [i for i,c in enumerate(choices) if c == {False}],
            [i for i,c in enumerate(choices) if len(c) == 2])

def decision(labels, token):
    if any(s == "outside" for s in labels):
        return "voltage-outside"
    if any(s == "uncertain" for s in labels):
        return "voltage-unresolved"
    return {"match":"paper-eligible", "different":"readback-different",
            None:"readback-absent"}[token]

def other(labels, token):
    rank = max({"covered":0, "uncertain":1, "outside":2}[s] for s in labels)
    if rank:
        return ("", "voltage-unresolved", "voltage-outside")[rank]
    return ( "readback-absent", "readback-different", "paper-eligible")[
        (token is not None) + (token == "match")]

def need(ok, case):
    if not ok:
        raise RuntimeError(case)

def main():
    ans = (
        (((3,3),),3,("covered",[],[])),
        (((3,3),),4,("outside",[0],[])),
        (((2,3),),3,("uncertain",[],[0])),
        ((None,(0,0)),3,("outside",[1],[0])),
        (((4,5),None),3,("uncertain",[],[1])),
        (((4,5),(4,5)),4,("covered",[],[])),
    )
    for tape,minimum,answer in ans:
        need(stage(tape,minimum)==reference(tape,minimum)==answer, (tape,minimum))
    n = 0
    for length in (1,2,3,4):
        for tape in product(MENU, repeat=length):
            for minimum in MINIMA:
                need(stage(tape,minimum)==reference(tape,minimum),(tape,minimum))
                n += 1
    m = 0
    for labels in product(("covered","uncertain","outside"),repeat=3):
        for token in ("match","different",None):
            need(decision(labels,token)==other(labels,token),(labels,token))
            m += 1
    tape=((4,5),(3,3),(3,4))
    labels=tuple(stage(tape[i:i+1],r)[0] for i,r in enumerate(MINIMA))
    need(labels==("covered","outside","covered"),labels)
    need(decision(labels,"match")=="voltage-outside",labels)
    print(f"anchors={len(ans)+1} ranges={n} decisions={m}")
    print("synthetic:",labels,"match",decision(labels,"match"))
if __name__ == "__main__":
    main()
