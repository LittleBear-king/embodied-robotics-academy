from itertools import product
from fractions import Fraction as Q

CAP, BLACK = 26, 2
VALUES = tuple(range(1,5))

def render(t,l,g):
    return min(CAP,BLACK+t*l*g)

def brute(code, pools):
    return tuple(v for v in product(*pools) if render(*v)==code)

def inverse(code,pools):
    if not BLACK < code <= CAP:
        return ()
    out=[]
    for t,l in product(*pools[:2]):
        target=code-BLACK
        q,r=divmod(target,t*l)
        if code<CAP:
            if r==0 and q in pools[2]:
                out.append((t,l,q))
        else:
            lo=q+(r!=0)
            out.extend((t,l,g) for g in pools[2] if g>=lo)
    return tuple(out)

def need(got,want):
    if got!=want:
        raise SystemExit(f"{got!r} != {want!r}")

def main():
    all_pools=(VALUES,)*3
    need(render(2,3,1),8)
    need(len(brute(14,all_pools)),9)
    need(brute(14,(VALUES,(3,),(1,))),((4,3,1),))
    need(brute(14,((2,),(3,),(1,))),())
    need((render(2,3,4),render(4,4,4)),(26,26))
    need((render(4,3,1),render(2,3,2)),(14,14))
    need((Q(14-BLACK,4),Q(14-BLACK,2)),(3,6))
    need((2*1+6*1,2*2,6*2),(8,4,12))
    need(len(brute(26,all_pools)),17)
    choices=(VALUES,(1,),(2,),(3,),(4,),(1,3),(2,4),())
    n=0
    for pools in product(choices,repeat=3):
        for code in range(0,28):
            need(brute(code,pools),inverse(code,pools))
            n+=1
    need(n,14336)
    print("9 anchors; 14336 worlds/pools: forward enumerator equals inverse quotient/bound")
    print("8->14: nine worlds, L=3/G=1 leaves T=4; 26 clips 17 worlds")

if __name__=="__main__":
    main()
