from fractions import Fraction as F
from itertools import product

S=(1,2,3)
B=(4,5,6)

def convert(p,params,kind):
    x,y,z=p
    scale,bias=params
    d=1 if kind=="点" else 0
    return 10*d-2*y,-3*d+2*x,scale*z+bias*d

def geometric(p,params,kind):
    # 按三根轴的世界向量逐段走，点才从纸面原点起走；不调用映射公式。
    scale,bias=params
    axes=((0,2,0),(-2,0,0),(0,0,scale))
    here=(10,-3,bias) if kind=="点" else (0,0,0)
    for steps,axis in zip(p,axes):
        there=axis if steps>=0 else tuple(-a for a in axis)
        for _ in range(abs(steps)):
            here=tuple(a+b for a,b in zip(here,there))
    return here

def enumerate_z(anchors):
    return frozenset((s,v) for s,v in product(S,B)
                     if all(convert((0,0,z),(s,v),"点")[2]==ref for z,ref in anchors))

def independent_z(anchors):
    z0,w0=anchors[0]
    others=[(z,w) for z,w in anchors if z!=z0]
    if others:
        z1,w1=others[0]
        slope=F(w1-w0,z1-z0)
        if slope not in S:
            return frozenset()
        intercept=w0-slope*z0
        if intercept not in B or any(w-w0!=slope*(z-z0) for z,w in anchors):
            return frozenset()
        return frozenset(((slope,intercept),))
    if any(w!=w0 for _,w in anchors):
        return frozenset()
    return frozenset((s,w0-s*z0) for s in S if w0-s*z0 in B)

def check(ok,label):
    if not ok:
        raise RuntimeError(label)

def main():
    good=(2,5)
    manual=(
        ((0,0,0),"点",(10,-3,5)),((1,0,0),"点",(10,-1,5)),
        ((0,1,0),"点",(8,-3,5)),((0,0,1),"点",(10,-3,7)),
        ((1,-2,1),"点",(14,-1,7)),((1,-2,1),"方向",(4,2,2)),
    )
    for p,k,want in manual:
        check(convert(p,good,k)==geometric(p,good,k)==want,(p,k))
    plane=((0,5),(0,5),(0,5))
    check(enumerate_z(plane)==independent_z(plane)=={(1,5),(2,5),(3,5)},"平面盲区")
    outer=plane+((1,7),)
    check(enumerate_z(outer)==independent_z(outer)=={good},"离面锚")
    check(enumerate_z(outer+((1,8),))==independent_z(outer+((1,8),))==set(),"互斥证词")
    check(convert((0,0,1),good,"方向")!=(10,-3,7),"方向不加原点")
    check(convert((1,-2,1),(3,5),"点")!=(14,-1,7),"平面误过者被留出查出")
    rows=aliases=0
    for a,b in product(product(range(3),range(4,10)),repeat=2):
        check(enumerate_z((a,b))==independent_z((a,b)),(a,b))
        rows+=1
    for p,s,v,k in product(product((-1,0,1),repeat=3),S,B,("点","方向")):
        check(convert(p,(s,v),k)==geometric(p,(s,v),k),(p,s,v,k))
        aliases+=1
    check((rows,aliases)==(324,486), "组合数")
    print(f"11 合成锚点，{rows} 组锚约束与差商、{aliases} 组向量路线独立一致。")
    print("平面三套候选，离面锚只留一套；点与方向不得混。未接实体或真实数据。")

if __name__=="__main__":
    main()
