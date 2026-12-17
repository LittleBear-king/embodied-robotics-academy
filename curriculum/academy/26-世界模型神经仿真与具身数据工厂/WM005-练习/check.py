"""Independent descriptors for invented paper cards, no physical system."""
from fractions import Fraction as F
from itertools import combinations, product

COORDS = (-2,-1,0,1,2)
MASKS = (frozenset((-1, 0, 1)), frozenset((-2, 0, 2)),
         frozenset((-2, -1)), frozenset((1, 2)))
PAIRS = [
    ((-1,2), (1,2)),
    ((-2,F(1,2)), (0,3), (2,F(1,2))),
    ((-2,2), (2,2)),
]

def need(cond, text):
    if not cond:
        raise ValueError(text)

def descriptor(beads, mask, queries):
    need(all(x in COORDS and m > 0 for x,m in beads), "mass fixture")
    need(mask <= set(COORDS), "mask outside domain")
    mass = sum(m for x,m in beads)
    need(mass > 0, "empty mass fixture")
    center = F(sum(m*x for x,m in beads),mass)
    moment = sum(m*(x-center)**2 for x,m in beads)
    lookup = {q: q in mask for q in queries}
    return mass, center, moment, lookup

def independent(beads, mask, queries):
    # Pairwise mass-weighted squared differences instead of centered coordinates.
    mass = sum(m for x,m in beads)
    xbar = F(sum(x*m for x,m in beads),mass)
    pair_sum = sum(p*q*(x-y)**2 for (x,p),(y,q) in combinations(beads,2))
    moment = F(pair_sum,mass)
    bit_word = sum(1 << i for i,x in enumerate(COORDS) if x in mask)
    lookup = {q: bool(bit_word & (1 << COORDS.index(q))) for q in queries}
    return mass, xbar, moment, lookup

def rejected(f):
    try:
        f()
    except ValueError:
        return
    raise RuntimeError("expected refusal")

def main():
    case_count = 0
    all_masks = [frozenset(x for x,on in zip(COORDS,flags) if on)
                 for flags in product((False,True), repeat=len(COORDS))]
    for beads, mask in product(PAIRS,all_masks):
        need(descriptor(beads,mask,COORDS)==independent(beads,mask,COORDS),"independent mismatch")
        case_count += 1
    a = descriptor(PAIRS[0],MASKS[0],COORDS)
    b = descriptor(PAIRS[1],MASKS[1],COORDS)
    c = descriptor(PAIRS[2],MASKS[0],COORDS)
    need(a[:3]==b[:3]==(4,0,4) and a[3]!=b[3],"same moments different cells")
    need(a[:2]==c[:2]==(4,0) and a[2]!=c[2] and a[3]==c[3],"same cells different moments")
    need(len(MASKS[2])==len(MASKS[3]) and MASKS[2]!=MASKS[3],"same count different support")
    rejected(lambda: descriptor(PAIRS[0],frozenset((5,)),COORDS))
    rejected(lambda: descriptor(((0,-1),),MASKS[0],COORDS))
    print("direct vs pairwise/bitset:",case_count)
    print("moment same/mask different:",a[:3],b[:3])
    print("mask same/moment different:",a[2],c[2])
    print("same count different support; two invalid inputs rejected")

if __name__ == "__main__":
    main()
