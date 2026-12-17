"""Static fictional board: cell-set and integer-mask agreement."""
from itertools import product

def need(ok, message):
    if not ok:
        raise ValueError(message)

def box(cells):
    if not cells:
        return None
    x, y = zip(*cells)
    return min(x), max(x)+1, min(y), max(y)+1

def shortlist(a, b):
    if a is None or b is None:
        return False
    return all(max(a[i],b[i]) < min(a[i+1],b[i+1]) for i in (0,2))

def rectangle(b):
    if b is None:
        return set()
    x0,x1,y0,y1 = b
    return set(product(range(x0,x1),range(y0,y1)))

def decode(mask, points):
    return {p for bit,p in enumerate(points) if mask & (1 << bit)}

def interval(l1,u1,l2,u2):
    return l1 & l2, u1 & u2

def lattice():
    points = tuple(product(range(3),repeat=2))
    n = 1 << len(points)
    sets = [decode(i,points) for i in range(n)]
    boxes = [box(s) for s in sets]
    rectangles = [rectangle(b) for b in boxes]
    possible_false = 0
    for i,a in enumerate(sets):
        for j,b in enumerate(sets):
            actual = bool(a & b)
            need(actual == bool(i & j), 'exact mask')
            broad = shortlist(boxes[i],boxes[j])
            need(broad == bool(rectangles[i] & rectangles[j]), 'rectangle enumeration')
            need(broad or not actual, 'valid enclosure cannot skip true witnesses')
            possible_false += broad and not actual
    return n*n, possible_false

def uncertainty():
    states = range(4)
    submasks = [[a for a in states if a & b == a] for b in states]
    bounds = [(a,b) for b in states for a in submasks[b]]
    checked = 0
    for (lo1,hi1),(lo2,hi2) in product(bounds,repeat=2):
        xs = [a & b for a,b in product(submasks[hi1],submasks[hi2])
              if a & lo1 == lo1 and b & lo2 == lo2]
        common = xs[0]
        union = 0
        for x in xs:
            common &= x
            union |= x
        need((common,union)==interval(lo1,hi1,lo2,hi2), 'bounded completion witness')
        checked += 1
    return checked

def main():
    a = {(0,0),(2,2)}
    b = {(1,1)}
    need(shortlist(box(a), box(b)) and not (a & b), 'hole')
    need(not shortlist(box({(0,0)}),box({(1,0)})), 'half-open edge')
    need(bool(box(a) and box(b)) and not shortlist((0,2,0,1),(1,3,1,2)), 'only one axis overlaps')
    need(not shortlist(None,box(a)), 'empty')
    coupled = [({(0,0)},{(1,0)}),({(1,0)},{(0,0)})]
    need(all(not (x & y) for x,y in coupled), 'coupled worlds never overlap')
    need(bool(set.union(*(x for x,_ in coupled)) & set.union(*(y for _,y in coupled))), 'outer overlap not existential for coupled worlds')
    cases, fp = lattice()
    print(f'ordered_pairs={cases}; box_false_positives={fp}; interval_pairs={uncertainty()}')
    print('hole=box_only; edge=disjoint; correlated=possible_outer_only')

if __name__ == '__main__':
    main()
