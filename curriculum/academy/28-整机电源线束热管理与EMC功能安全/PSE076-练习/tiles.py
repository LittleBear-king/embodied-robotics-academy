from itertools import permutations,product
from math import prod


def check(m):
    if len(m) != 3 or any(len(row) != 3 for row in m) or any(
        type(v) is not int for row in m for v in row
    ):
        raise ValueError("bad classroom array")


def minors(m):
    check(m)
    (a,b,c),(d,e,f),(g,h,i) = m
    return a*(e*i-f*h)-b*(d*i-f*g)+c*(d*h-e*g)


def signed(m):
    check(m)
    total = 0
    for p in permutations(range(3)):
        inversions = sum(p[i] > p[j] for i in range(3) for j in range(i+1,3))
        total += (-1)**inversions * prod(m[i][p[i]] for i in range(3))
    return total


def require(ok,label):
    if not ok:
        raise RuntimeError(label)


def main():
    examples = [
        (((1,0,0),(0,1,0),(0,0,1)),1),
        (((0,1,0),(1,0,0),(0,0,1)),-1),
        (((1,1,0),(1,1,0),(0,0,1)),0),
        (((1,2,3),(0,1,4),(5,6,0)),1),
    ]
    for m,v in examples:
        require(minors(m)==signed(m)==v,"worked witness")
    counters = {-1:0,0:0,1:0}
    for v in product((-1,0,1),repeat=9):
        m = (v[:3],v[3:6],v[6:])
        ans = minors(m)
        require(ans == signed(m), "exact independent results")
        require(ans == signed(tuple(zip(*m))), "transpose")
        require(-ans == signed((m[1],m[0],m[2])), "row swap")
        counters[(ans>0)-(ans<0)]+=1
    require(sum(counters.values())==19683 and counters[-1]==counters[1],"finite grid")
    for bad in [((0,0,0),(0,0,0)), ((0,0),(0,0,0),(0,0,0)),
                ((True,0,0),(0,0,0),(0,0,0)), ((0.0,0,0),(0,0,0),(0,0,0))]:
        for f in (signed,minors):
            try:
                f(bad)
            except ValueError:
                pass
            else:
                raise RuntimeError("bad paper array")
    print("PSE076 fictional arrays=19683", " ".join(f"{k}:{v}" for k,v in counters.items()))
    print("worked=4 malformed=4 swaps+transpose=yes")


if __name__ == "__main__":
    main()
