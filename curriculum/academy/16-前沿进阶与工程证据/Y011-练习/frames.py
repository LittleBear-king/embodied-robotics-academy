from itertools import product, permutations

def det(m):
    a,b,c=m
    return (a[0]*(b[1]*c[2]-b[2]*c[1])
            -a[1]*(b[0]*c[2]-b[2]*c[0])
            +a[2]*(b[0]*c[1]-b[1]*c[0]))

def valid(m):
    return det(m)==1 and all(
        sum(x*y for x,y in zip(a,b))==int(i==j)
        for i,a in enumerate(m) for j,b in enumerate(m))

def transform(m,t,p,weight):
    return tuple(sum(x*y for x,y in zip(row,p))+weight*s for row,s in zip(m,t))

def back(m,t,p,weight):
    return transform(tuple(zip(*m)),(0,0,0),
                     tuple(x-weight*s for x,s in zip(p,t)),0)

def matrix(axes,signs):
    return tuple(tuple(signs[i] if axes[i]==j else 0 for j in range(3)) for i in range(3))

def independent(axes,signs,t,p,weight):
    # 先按坐标轴路由，再移动锚；不用矩阵乘法或转置。
    out=[0,0,0]
    for native_axis,value in enumerate(p):
        destination=axes.index(native_axis)
        out[destination]=signs[destination]*value
    if weight:
        out=[x+y for x,y in zip(out,t)]
    return tuple(out)

def check(ok,label):
    if not ok:
        raise RuntimeError(label)

def main():
    axes=(2,0,1); signs=(1,-1,-1)
    r=matrix(axes,signs); t=(4,2,1)
    anchors=(
      ((0,0,0),1,(4,2,1)), ((1,0,0),1,(4,1,1)),
      ((0,1,0),1,(4,2,0)), ((0,0,1),1,(5,2,1)),
      ((1,2,3),1,(7,1,-1)), ((1,2,3),0,(3,-1,-2)),
      ((2,1,1),1,(5,0,0)), ((4,2,2),1,(6,-2,-1)),
    )
    for p,w,expected in anchors:
        check(transform(r,t,p,w)==expected==independent(axes,signs,t,p,w),p)
        check(back(r,t,expected,w)==p,"逆向")
    check(back(r,t,(0,0,0),1)==(2,1,-4),"逆平移")
    check(not valid(matrix((0,1,2),(-1,1,1))),"单轴镜像不能叫旋转")
    check(transform(tuple(zip(*r)),t,(1,2,3),1)!=(7,1,-1),"反向错误")
    count=0
    rotations=0
    triples=tuple(product((-1,0,1),repeat=3))
    for ax,sgn in product(permutations(range(3)),product((-1,1),repeat=3)):
        m=matrix(ax,sgn)
        if not valid(m):
            continue
        rotations+=1
        for shift,p,w in product(triples,triples,(0,1)):
            world=transform(m,shift,p,w)
            check(world==independent(ax,sgn,shift,p,w) and back(m,shift,world,w)==p,(ax,sgn,shift,p,w))
            count+=1
    check((rotations,count)==(24,34992),(rotations,count))
    print(f"11 合成锚点、{rotations} 个保定向轴置换、{count} 个点/方向组合独立一致。")
    print("相机原点→(4,2,1)，点(1,2,3)→(7,1,-1)，方向→(3,-1,-2)。无设备或图像。")

if __name__ == "__main__":
    main()
