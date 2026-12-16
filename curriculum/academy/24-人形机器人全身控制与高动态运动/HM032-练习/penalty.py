from fractions import Fraction as F

CARDS = (("A",0,9),("B",0,6),("C",1,1),("D",2,0),("E",3,1))


def need(ok,label):
    if not ok:
        raise ValueError(label)


def hard(cap):
    allowed = [(base,key) for key,size,base in CARDS if size <= cap]
    if not allowed:
        return set()
    best = min(base for base,_ in allowed)
    return {key for base,key in allowed if base==best}


def soft(cap, weight):
    need(weight>=0,"nonnegative penalty")
    scores = {key:base + weight*max(0,size-cap) for key,size,base in CARDS}
    best = min(scores.values())
    return {key for key, score in scores.items() if score==best}


def cutoff(cap):
    allowed = [base for _,size,base in CARDS if size<=cap]
    need(bool(allowed),"no hard-feasible comparator")
    b = min(allowed)
    choices = [F(b-base,size-cap) for _,size,base in CARDS if size>cap]
    return max(choices) if choices else None


def main():
    need(hard(0)=={"B"} and cutoff(0)==5,"hard witness and cutoff")
    need(soft(0,F(5))=={"B","C"} and soft(0,F(6))=={"B"},"boundary tie")
    need(soft(0,F(0))=={"D"} and soft(0,F(4))=={"C"},"violating optimum")
    n=0
    for cap in range(4):
        t = cutoff(cap)
        for w in (F(i,4) for i in range(29)):
            expected = t is None or w>t
            need((soft(cap,w)==hard(cap))==expected,"enumeration versus cutoff theorem")
            n += 1
    need(not hard(-1) and bool(soft(-1,F(10))),"soft cannot prove feasibility")
    for thunk in (lambda: cutoff(-1),lambda: soft(0,F(-1))):
        try:
            thunk()
        except ValueError:
            continue
        raise RuntimeError("invalid request accepted")
    print("exact cutoff comparisons:",n)
    print("cap zero cutoff and boundary tie:",cutoff(0),sorted(soft(0,F(5))))
    print("strict equivalence, empty hard domain and invalid penalty: OK")


if __name__ == "__main__":
    main()
