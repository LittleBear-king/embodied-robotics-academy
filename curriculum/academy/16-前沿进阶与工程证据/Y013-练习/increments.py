from itertools import product

ROT=(((1,0),(0,1)),((0,-1),(1,0)),((-1,0),(0,-1)),((0,1),(-1,0)))

def rotate(k,p):
    return tuple(sum(a*b for a,b in zip(row,p)) for row in ROT[k%4])

def plus(p,q):
    return tuple(a+b for a,b in zip(p,q))

def compose(a,b):
    ra,ta=a
    rb,tb=b
    return ((ra+rb)%4,plus(ta,rotate(ra,tb)))

def inverse(a):
    r,t=a
    return (-r%4,rotate(-r,tuple(-x for x in t)))

def apply(a,p):
    return plus(rotate(a[0],p),a[1])

def independent(a,p):
    # 逐次画四分之一转，得到位置，再明确地移动原点，不做矩阵点积。
    x,y=p
    for _ in range(a[0]%4):
        x,y=-y,x
    return x+a[1][0],y+a[1][1]

def check(ok,label):
    if not ok:
        raise RuntimeError(label)

def main():
    t=(1,(3,2)); shift=(0,(1,0)); spin=(1,(0,0)); mixed=(1,(1,0))
    check(compose(shift,t)==(1,(4,2)),"左平移")
    check(compose(t,shift)==(1,(3,3)),"右平移")
    check(compose(spin,t)==(2,(-2,3)),"左旋转")
    check(compose(t,spin)==(2,(3,2)),"右旋转")
    check(compose(mixed,t)==(2,(-1,3)),"左混合")
    check(compose(t,mixed)==(2,(3,3)),"右混合")
    anchored=(1,(5,-1))
    check(compose(anchored,t)==compose(t,spin),"同原点世界旋转")
    check(compose(compose(t,shift),inverse(t))==(0,(0,1)),"平移换参考")
    check(compose(compose(t,mixed),inverse(t))==(1,(5,0)),"混合共轭")
    check(apply(compose(t,mixed),(1,0))==(2,3),"作用于独立点")
    check(compose(compose(t,mixed),inverse(t))!=compose(inverse(t),compose(t,mixed)),"两种残差表达不同")
    coords=tuple(product((-1,0,1),repeat=2))
    cases=0
    for r,k,s,u,p in product(range(4),range(4),coords,coords,coords):
        a,b=(r,s),(k,u)
        left=compose(b,a)
        right=compose(a,b)
        check(apply(left,p)==independent(b,independent(a,p)),("左",a,b,p))
        check(apply(right,p)==independent(a,independent(b,p)),("右",a,b,p))
        check(compose(left,inverse(a))==b and compose(inverse(a),right)==b,"恢复指定残差")
        check(compose(compose(compose(a,b),inverse(a)),a)==right,"共轭等价")
        cases+=1
    check(cases==11664,cases)
    print(f"11 合成锚点，{cases} 组双顺序基点与增量恢复检查通过。")
    print("T 原点(3,2)：左平移(4,2)，右平移(3,3)；左旋绕世界原点，右旋保工具原点。")

if __name__=="__main__":
    main()
