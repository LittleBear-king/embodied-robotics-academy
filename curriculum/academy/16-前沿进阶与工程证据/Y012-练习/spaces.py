from itertools import product

DIRECTIONS=((1,0),(0,1),(-1,0),(0,-1))

def forward(l1,l2,q1,q2):
    c1,s1=DIRECTIONS[q1%4]
    c2,s2=DIRECTIONS[(q1+q2)%4]
    return l1*c1+l2*c2,l1*s1+l2*s2,(q1+q2)%4

def inverse(l1,l2,target):
    return frozenset((q1,q2) for q1,q2 in product(range(4),repeat=2)
                     if forward(l1,l2,q1,q2)[:2]==target)

def by_elbow(l1,l2,target):
    # 按世界绝对杆向独立放置肘、读端点余量，再恢复相对关节号。
    tx,ty=target
    result=set()
    elbows={(l1,0):0,(0,l1):1,(-l1,0):2,(0,-l1):3}
    links={(l2,0):0,(0,l2):1,(-l2,0):2,(0,-l2):3}
    for (ex,ey),first in elbows.items():
        residue=tx-ex,ty-ey
        if residue in links:
            result.add((first,(links[residue]-first)%4))
    return frozenset(result)

def jacobian(l1,l2,q1,q2):
    c,s=DIRECTIONS[q1%4]
    C,S=DIRECTIONS[(q1+q2)%4]
    return ((-l1*s-l2*S,-l2*S),(l1*c+l2*C,l2*C))

def check(ok,label):
    if not ok:
        raise RuntimeError(label)

def main():
    manual=(
        ((2,2,0,0),(4,0,0)),((2,2,0,1),(2,2,1)),
        ((2,2,1,3),(2,2,0)),((2,2,3,2),(0,0,1)),
        ((2,2,0,3),(2,-2,3))
    )
    for inp,goal in manual:
        check(forward(*inp)==goal,inp)
    check(inverse(2,2,(2,2))=={(0,1),(1,3)},"同位置双姿态")
    check({q for q in inverse(2,2,(2,2)) if forward(2,2,*q)[2]==0}=={(1,3)},"加朝向")
    check(inverse(2,2,(0,0))=={(q,2) for q in range(4)},"折叠四值")
    check(not inverse(2,2,(5,0)),"半径外")
    check(not inverse(2,2,(1,0)),"四分格未达，不推出连续无解")
    check(jacobian(2,2,0,0)==((0,0),(4,2)),"伸直局部")
    check(jacobian(2,2,0,1)==((-2,-2),(2,0)),"弯臂局部")
    count=0
    matrices=0
    for l1,l2 in product(range(1,4),repeat=2):
        for target in product(range(-6,7),repeat=2):
            check(inverse(l1,l2,target)==by_elbow(l1,l2,target),(l1,l2,target))
            count+=1
        for q1,q2 in product(range(4),repeat=2):
            (a,b),(c,d)=jacobian(l1,l2,q1,q2)
            check(a*d-b*c==l1*l2*DIRECTIONS[q2][1],"行列式")
            matrices+=1
    check((count,matrices)==(1521,144),(count,matrices))
    print(f"12 合成锚点，{count} 组逐关节与肘余量独立一致，{matrices} 个雅可比行列式复算。")
    print("两组关节可达(2,2)但朝向不同；四分格不可达不等于连续不可达。无设备。")

if __name__=="__main__":
    main()
