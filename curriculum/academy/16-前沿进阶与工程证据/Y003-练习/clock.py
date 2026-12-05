from itertools import product

CAM = ("相机合成","计数甲","段二","格")
MECH = ("机械合成","计数乙","段四","格")
LINK = (CAM,MECH,"共同事件甲乙","桥修订二")
DOMAINS = (CAM, MECH)

def bridge(domains, revision, anchors):
    if domains != DOMAINS or revision != LINK[-1] or len(anchors) != 2:
        return "缺少匹配桥", ()
    if any(lo>hi for lo,hi in anchors):
        return "区间错误", ()
    (lo1,hi1),(lo2,hi2)=anchors
    worlds=[]
    for a in range(1,4):
        lower=max(-4,lo1-a,lo2-3*a)
        upper=min(4,hi1-a,hi2-3*a)
        worlds.extend((a,b) for b in range(lower,upper+1))
    return ("条件映射" if worlds else "模型不相容"), tuple(worlds)

def independent(anchors):
    return tuple((a,b) for a,b in product((1,2,3),range(-4,5))
                 if all(lower <= a*x+b <= upper
                        for x,(lower,upper) in zip((1,3),anchors)))

def limits(xs):
    xs = tuple(xs)
    return min(xs),max(xs)

def check(condition,label):
    if not condition:
        raise RuntimeError(label)

def main():
    normal = ((0,2),(4,6))
    name,worlds=bridge(DOMAINS,LINK[-1],normal)
    check(name=="条件映射","合格桥")
    check(worlds==((1,1),(2,-2),(2,-1),(2,0),(3,-3)),"五世界")
    now=limits(2*a+b for a,b in worlds)
    later=limits(4*a+b for a,b in worlds)
    gap=limits(2*a for a,b in worlds)
    check((now,later,gap)==((2,4),(5,9),(2,6)),"映射界与同桥时差")
    check((later[0]-now[1],later[1]-now[0])==(1,7),"边际外界")
    check({("先" if 2*a+b<3 else "同" if 2*a+b==3 else "后")
           for a,b in worlds}=={"先","同","后"},"次序不可定")
    check(bridge((CAM,("机械合成","计数乙","段五","格")),LINK[-1],normal)[0]
          =="缺少匹配桥","跨段")
    check(bridge(DOMAINS,"桥修订一",normal)[0]=="缺少匹配桥","过期桥")
    check(bridge(DOMAINS,LINK[-1],((2,1),(4,6)))[0]=="区间错误","反区间")
    check(bridge(DOMAINS,LINK[-1],((3,3),(1,1)))[0]=="模型不相容","逆顺序")
    spans=tuple((lo,hi) for lo in range(-2,7) for hi in range(lo,7))
    count=0
    for anchors in product(spans,repeat=2):
        status,candidates=bridge(DOMAINS,LINK[-1],anchors)
        witness=independent(anchors)
        check(candidates==witness and (status=="条件映射")==bool(witness),anchors)
        count+=1
    check(count==2025,count)
    print(f"9 合成锚点通过；{count} 组交集约束与逐世界枚举一致。")
    print("五世界：映射[2,4]与[5,9]，共享时差[2,6]，边际外界[1,7]。未接时钟或设备。")

if __name__ == "__main__":
    main()
