"""WM056: deterministic fictional paper-card rounds, no external inputs."""
from fractions import Fraction as Q
from itertools import product

def require(ok):
    if not ok:
        raise RuntimeError("WM056 check failed")

def formula(rows):
    if not rows or any(s not in "SFUCV" for s in rows):
        raise ValueError("empty ledger or unknown status")
    # C: administrative censoring; U: unknown result; V: unscorable record.
    # The estimand remains all eligible starts; none of these is a known zero.
    n = len(rows)
    s = rows.count("S")
    f = rows.count("F")
    return Q(s,n), Q(n-f,n)

def enumerate_completions(rows):
    gaps = [i for i,s in enumerate(rows) if s not in "SF"]
    known = [s == "S" for s in rows]
    outcomes = set()
    for guess in product((False,True), repeat=len(gaps)):
        record = known[:]
        for i,b in zip(gaps,guess):
            record[i] = b
        outcomes.add(Q(sum(record),len(record)))
    return min(outcomes),max(outcomes),len(outcomes)

def main():
    count = 0
    for n in range(1,6):
        for rows in product("SFUCV",repeat=n):
            lo,hi,k = enumerate_completions(rows)
            require(formula(rows) == (lo,hi))
            require(k == 1+sum(s not in "SF" for s in rows))
            count += 1
    rows = "SSFFFCUU"
    lo,hi = formula(rows)
    observed = Q(rows.count("S"),sum(s in "SF" for s in rows))
    deleted = Q(rows.count("S"),sum(s != "F" for s in rows))
    require((lo,hi,observed,deleted) == (Q(1,4),Q(5,8),Q(2,5),Q(2,5)))
    require(observed == deleted and sum(s in "SF" for s in rows) == 5)
    require(formula("SSCUU") != (lo,hi))
    require(formula("FFFF")==(0,0))
    require(formula("UUUU")==(0,1))
    require(formula("SSFF")== (Q(1,2),Q(1,2)))
    print("ledger / enumeration pairs:",count)
    print("full-denominator partial-identification limits:",lo,hi)
    print("coincidental equal ratios from different denominators:",observed,deleted)

if __name__ == "__main__":
    main()
