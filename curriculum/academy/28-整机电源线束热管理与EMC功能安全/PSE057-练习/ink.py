from fractions import Fraction
from itertools import product


def check(weights, local):
    if not weights or len(weights) != len(local):
        raise ValueError("classroom shape")
    if any(type(v) is not Fraction or not 0 <= v <= 1 for v in (*weights, *local)):
        raise ValueError("exact classroom chance")
    if sum(weights) != 1:
        raise ValueError("classroom weights")


def traverse(weights, local):
    check(weights, local)
    table = {(a,b): Fraction(0) for a,b in product(range(2), repeat=2)}
    for w, p in zip(weights, local):
        for a, b in table:
            table[a,b] += w * (p if a else 1-p) * (p if b else 1-p)
    return table


def moments(weights, local):
    check(weights, local)
    e = sum(w*p for w,p in zip(weights, local))
    h = sum(w*p*p for w,p in zip(weights, local))
    return {(0,0): 1-2*e+h, (0,1): e-h, (1,0): e-h, (1,1): h}


def require(condition, label):
    if not condition:
        raise RuntimeError(label)


def main():
    half = Fraction(1,2)
    weights = (half, half)
    local = (Fraction(1,4), Fraction(3,4))
    t = traverse(weights, local)
    require(t[(1,1)] == Fraction(5,16), "shared amber")
    require(t[(0,1)] == Fraction(3,16), "shared mismatch")
    require(traverse(weights, (half,half))[(1,1)] == Fraction(1,4), "same marginal")
    require(traverse(weights, local[::-1]) == t, "relabel")
    grid = tuple(Fraction(i, 4) for i in range(5))
    total_cases = 0
    for w, a, b in product(grid, repeat=3):
        probs, r = (w, 1-w), (a,b)
        t = traverse(probs, r)
        require(t == moments(probs, r), "dual")
        require(sum(t.values()) == 1 and min(t.values()) >= 0, "normalization")
        marginal = t[(1,0)] + t[(1,1)]
        require(t[(1,1)]-marginal*marginal == w*(1-w)*(a-b)**2, "paper variance")
        total_cases += 1
    bad = [((),()), ((half,half),(half,)), ((half,half),(half,0.5)),
           ((half,), (half,)), ((Fraction(1),),(Fraction(2),))]
    for args in bad:
        for f in (moments,traverse):
            try:
                f(*args)
            except ValueError:
                pass
            else:
                raise RuntimeError("bad classroom case accepted")
    print(f"PSE057 fictional distributions={total_cases} cells_each=4")
    print("worked=4 malformed=5 same-marginal contrast=yes")


if __name__ == "__main__":
    main()
