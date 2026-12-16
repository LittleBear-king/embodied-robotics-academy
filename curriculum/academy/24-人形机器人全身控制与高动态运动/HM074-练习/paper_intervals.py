"""Exact finite intervals for static classroom paper labels."""
from fractions import Fraction as F
from itertools import combinations_with_replacement, product
from math import ceil, floor


def require(valid, reason):
    if not valid:
        raise RuntimeError(reason)


def individual(a,C,R,S):
    return max(0,a-R), min(C,a+R,S-a)


def shared(alpha,beta,C,R,S):
    if alpha > beta:
        raise ValueError("reversed range for printed labels")
    return max(0,beta-R), min(C,alpha+R,S-beta)


def allowed_input(C,R,S):
    return -R,min(C+R,S,F(S+R,2))


def direct(a,b,C,R,S):
    return 0 <= b <= C and abs(a-b) <= R and a+b <= S


def half_candidates(lo,hi):
    return {F(k,2) for k in range(ceil(2*lo),floor(2*hi)+1)}


def integer_candidates(lo,hi):
    return set(range(ceil(lo),floor(hi)+1))


def main():
    require(allowed_input(4,1,6) == (-1,F(7,2)), "paper range")
    require(shared(0,3,4,1,6) == (2,1), "no common printed number")
    require(shared(1,3,4,1,6) == (2,2), "common singleton")
    require(individual(F(7,2),4,1,6) == (F(5,2),F(5,2)), "rational singleton")
    require(not integer_candidates(*individual(F(7,2),4,1,6)), "no integer singleton")
    require(individual(4,4,1,6) == (3,2), "single paper is impossible")
    require(shared(0,3,4,2,6) == (1,2), "changed bound")
    try:
        shared(3,1,4,1,6)
    except ValueError:
        pass
    else:
        raise RuntimeError("reversed range accepted")

    labels = tuple(F(k,2) for k in range(-2,9))
    singles = spans = 0
    for C,R,S in product(range(4),repeat=3):
        numbers = tuple(F(k,2) for k in range(2*C+1))
        candidates = {a:{b for b in numbers if direct(a,b,C,R,S)} for a in labels}
        for a in labels:
            lo,hi = individual(a,C,R,S)
            require(candidates[a] == half_candidates(lo,hi), ("paper candidates",a,C,R,S))
            require({b for b in candidates[a] if b.denominator == 1} ==
                    integer_candidates(lo,hi), ("integer candidates",a,C,R,S))
            singles += 1
        for alpha,beta in combinations_with_replacement(labels,2):
            pages = [a for a in labels if alpha <= a <= beta]
            common = set.intersection(*(candidates[a] for a in pages))
            lo,hi = shared(alpha,beta,C,R,S)
            require(common == half_candidates(lo,hi), ("common",alpha,beta,C,R,S))
            require({b for b in common if b.denominator == 1} == integer_candidates(lo,hi),
                    ("integer common",alpha,beta,C,R,S))
            first,last = allowed_input(C,R,S)
            require(all(candidates[a] for a in pages) == (first <= alpha <= beta <= last),
                    ("all pages",alpha,beta,C,R,S))
            spans += 1
    print("PAPER individual_domain=[-1,7/2] shared_for_0_to_3=empty shared_for_1_to_3=2")
    print("PAPER at_7/2 rational_candidate=5/2 integer_candidate=none")
    print(f"PASS single_pages={singles} ranges={spans} independent_routes=2")


if __name__ == "__main__":
    main()
