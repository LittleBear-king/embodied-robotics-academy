from fractions import Fraction as F
from itertools import product

def neg(q):
    return tuple(-a for a in q)

def dot(q,p):
    return sum(a*b for a,b in zip(q,p))

def matrix(q):
    w,x,y,z=q
    return ((1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)),
            (2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)),
            (2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)))

def hamilton(q,p):
    w,x,y,z=q
    a,b,c,d=p
    return (w*a-x*b-y*c-z*d,w*b+x*a+y*d-z*c,
            w*c-x*d+y*a+z*b,w*d+x*c-y*b+z*a)

def transport(q,p):
    w,x,y,z=q
    return hamilton(hamilton(q,(0,*p)),(w,-x,-y,-z))[1:]

def choices(previous,q):
    alignment=dot(previous,q)
    if alignment==0:
        return frozenset((q,neg(q)))
    return frozenset((q if alignment>0 else neg(q),))

def independent(previous,q):
    scored=[(sum((a-b)**2 for a,b in zip(previous,p)),p) for p in (q,neg(q))]
    least=min(score for score,_ in scored)
    return frozenset(p for score,p in scored if score==least)

def lift(raw,anchor):
    points=[anchor]
    if raw[0] not in (anchor,neg(anchor)):
        raise ValueError("锚不属于首姿态")
    for q in raw[1:]:
        variants=choices(points[-1],q)
        if len(variants)!=1:
            return tuple(points),"并列待证"
        points.append(next(iter(variants)))
    return tuple(points),"局部连续代表"

def check(ok,label):
    if not ok:
        raise RuntimeError(label)

def main():
    a=(1,0,0,0); b=(0,1,0,0)
    c=(F(3,5),F(4,5),0,0); d=(-F(3,5),F(4,5),0,0)
    seq=(a,c,b,d,neg(a))
    check(matrix(a)==matrix(neg(a)),"恒等双覆盖")
    check(matrix(b)==matrix(neg(b))==((1,0,0),(0,-1,0),(0,0,-1)),"半圈双覆盖")
    check(dot(a,neg(a))==-1 and abs(dot(a,neg(a)))==1,"符号距离")
    check(choices(a,c)=={c} and choices(a,neg(c))=={c},"输入反号不改选择")
    check(choices(a,b)=={b,neg(b)},"正交并列")
    check(lift((a,b),a)==((a,),"并列待证"),"不伪接并列")
    check(lift(seq,a)==(seq,"局部连续代表"),"整圈路径的端点符号")
    check(matrix(seq[0])==matrix(seq[-1]),"首尾姿态相合")
    check(lift(seq,neg(a))[0]==tuple(neg(q) for q in seq),"选择整体反号")
    card=[tuple(s if j==i else 0 for j in range(4)) for i in range(4) for s in (-1,1)]
    halfs=list(product((-F(1,2),F(1,2)),repeat=4))
    axial=[(m*x,n*y,0,0) for x,y in ((F(3,5),F(4,5)),(F(4,5),F(3,5)))
           for m,n in product((-1,1),repeat=2)]
    pool=tuple(card+halfs+axial)
    check(len(set(pool))==32 and all(dot(q,q)==1 for q in pool),"有限单位池")
    pair_count=point_count=seq_count=0
    for q,p in product(pool,repeat=2):
        check(choices(q,p)==independent(q,p),"符号最邻近")
        pair_count+=1
    for q in pool:
        for p in product((-1,0,1),repeat=3):
            via_matrix=tuple(sum(a*b for a,b in zip(row,p)) for row in matrix(q))
            check(via_matrix==transport(q,p)==transport(neg(q),p),"矩阵与夹乘")
            point_count+=1
    for signs in product((-1,1),repeat=5):
        raw=tuple(q if s>0 else neg(q) for q,s in zip(seq,signs))
        check(lift(raw,a)==(seq,"局部连续代表"),"五帧任意变号")
        seq_count+=1
    check((pair_count,point_count,seq_count)==(1024,864,32),"组合数")
    print("10 合成锚点，1024 符号对/864 矩阵夹乘/32 序列反号均复算。")
    print("q与-q同姿态；相对半圈并列不硬选；连续代表整圈首尾可反号。未接任何设备。")

if __name__=="__main__":
    main()
