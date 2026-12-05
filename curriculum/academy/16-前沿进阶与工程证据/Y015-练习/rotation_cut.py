from itertools import product

def canonical(k,n):
    half=n//2
    return (k+half)%n-half

def shortest(a,b,n):
    delta=(b-a)%n
    if 2*delta==n:
        return (-delta,delta)
    return (delta if 2*delta<n else delta-n,)

def ring_routes(a,b,n):
    # 独立按环邻接逐步行走；不使用 b-a、最短距离公式或主值函数。
    ring=tuple(range(n))
    start=a%n
    goal=b%n
    up=dict(zip(ring,ring[1:]+ring[:1]))
    down={y:x for x,y in up.items()}
    one=other=start
    if one==goal:
        return (0,)
    for length in range(1,n):
        one=up[one]
        other=down[other]
        result=tuple(s for s,cur in ((-length,other),(length,one)) if cur==goal)
        if result:
            return result
    raise RuntimeError("有限环必可达")

def quarter(axis,p):
    x,y,z=p
    return {"x":(x,-z,y),"y":(z,y,-x),"z":(-y,x,z)}[axis]

def quat_matrix(q):
    w,x,y,z=q
    return ((1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)),
            (2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)),
            (2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)))

def check(ok,label):
    if not ok:
        raise RuntimeError(label)

def main():
    known=[
        (3,5,8,(2,)),(5,3,8,(-2,)),(0,4,8,(-4,4)),
        (4,-4,8,(0,)),(-3,3,8,(-2,)),(0,3,7,(3,)),
        (0,4,7,(-3,)),(7,0,8,(1,)),(0,7,8,(-1,)),
    ]
    for a,b,n,out in known:
        check(shortest(a,b,n)==ring_routes(a,b,n)==out,(a,b,n))
    check((canonical(3,8),canonical(5,8),canonical(4,8))==(3,-3,-4),"主值切口")
    seed=(0,0,1)
    check(quarter("y",quarter("x",seed))==(0,-1,0), "先x后y")
    check(quarter("x",quarter("y",seed))==(1,0,0), "先y后x")
    check(quat_matrix((0,1,0,0))==quat_matrix((0,-1,0,0))==
          ((1,0,0),(0,-1,0),(0,0,-1)), "四元数双覆盖")
    count=0
    for n,a,b in product(range(2,17),range(-8,9),range(-8,9)):
        opt=shortest(a,b,n)
        rep=canonical(b-a,n)
        check(opt==ring_routes(a,b,n) and rep in opt and
              canonical(rep,n)==rep and (rep-(b-a))%n==0,(n,a,b))
        count+=1
    check(count==4335,count)
    print(f"13 合成锚点、{count} 个环路径独立复算；主值不等于连续轨迹。")
    print("八格 3→5 的最短差+2；相隔半圈时保留(-4,4)；异轴次序不可交换。无设备。")

if __name__=="__main__":
    main()
