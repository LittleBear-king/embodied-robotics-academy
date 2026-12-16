from fractions import Fraction as F

S_MASS = (("A", F(3, 4)), ("B", F(1, 4)), ("C", F(0)))
S_ERR = (("A", F(1)), ("B", F(3)))
OVERLAP = (("A", F(1, 4)), ("B", F(3, 4)), ("C", F(0)))
T_MASS = (("A", F(1, 4)), ("B", F(1, 4)), ("C", F(1, 2)))
LOW = (("A", F(1)), ("B", F(5)), ("C", F(1)))
HIGH = (("A", F(1)), ("B", F(5)), ("C", F(9)))

def need(ok, reason):
    if not ok:
        raise ValueError(reason)

def dictionary(rows):
    d = dict(rows)
    need(len(d) == len(rows), "duplicate")
    return d

def masses(rows):
    d = dictionary(rows)
    need(sum(d.values()) == 1 and all(x >= 0 for x in d.values()), "mass")
    return d

def risk(m, e):
    p, err = masses(m), dictionary(e)
    need(all(x >= 0 for x in err.values()), "negative")
    need(all(k in err for k, v in p.items() if v), "missing")
    return sum((v*err[k] for k, v in p.items() if v), F(0))

def reweight(source, target, source_err):
    p, q, err = masses(source), masses(target), dictionary(source_err)
    need(all(p.get(k, 0) > 0 for k, v in q.items() if v), "unsupported")
    return sum((p[k]*(q[k]/p[k])*err[k] for k, v in q.items() if v), F(0))

def bounds(m, known, max_loss):
    p, err = masses(m), dictionary(known)
    need(max_loss >= 0 and all(0 <= l <= max_loss for l in err.values()), "bound")
    observed = sum((v*err[k] for k, v in p.items() if k in err), F(0))
    unknown = sum((v for k, v in p.items() if k not in err), F(0))
    return observed, observed + unknown*max_loss

def reject(fn, expected):
    try:
        fn()
    except ValueError as exc:
        need(str(exc) == expected, "wrong_rejection")
    else:
        raise ValueError("bad_accept")

def main():
    need(risk(S_MASS, S_ERR) == F(3, 2), "source")
    need(reweight(S_MASS, OVERLAP, S_ERR) == risk(OVERLAP, S_ERR) == F(5, 2), "stable")
    need(risk(OVERLAP, HIGH) == 4, "conditional")
    need((risk(T_MASS, LOW), risk(T_MASS, HIGH)) == (2, 6), "worlds")
    need(bounds(T_MASS, HIGH[:2], 10) == (F(3, 2), F(13, 2)), "observed_bound")
    need(bounds(T_MASS, S_ERR, 10) == (1, 6), "assumed_bound")
    reject(lambda: reweight(S_MASS, T_MASS, S_ERR), "unsupported")
    reject(lambda: risk(T_MASS, LOW[:2]), "missing")
    reject(lambda: risk((("A", F(1, 2)),), LOW), "mass")
    reject(lambda: risk((("A", F(1)), ("A", F(0))), LOW), "duplicate")
    reject(lambda: bounds(T_MASS, HIGH, 4), "bound")
    print("source=3/2; overlap-only invariant=5/2; same overlap mass but changed B loss=4")
    print("indistinguishable unlabeled target mixtures: low=2 high=6")
    print("known target A/B and cap 10: [3/2,13/2]; source plug-in conditional bound [1,6]")
    print("unsupported, missing, mass, duplicate, bound rejected; authored finite tables only")

if __name__ == "__main__":
    main()
