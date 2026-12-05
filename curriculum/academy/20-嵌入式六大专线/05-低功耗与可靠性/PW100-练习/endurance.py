from itertools import product
from collections import namedtuple

World = namedtuple("World", "capacity reserve startup wait active pre_time wait_time active_time")

def formula(world):
    if None in world:
        return None
    q,r,s,w,a,u,v,t = world
    if q < r+s:
        return ("不进入",0,0,q-r)
    n,rest = divmod(q-r-s,w+a)
    return ("模型已算",n,u+n*(v+t),rest)

def event_replay(world):
    if None in world:
        return None
    q,r,s,w,a,u,v,t = world
    if q-s < r:
        return ("不进入",0,0,q-r)
    # 单独推进每个事件，未提交的一轮不进入指标。
    staged = q-s
    clock = u
    checkpoints = [(0, clock, staged-r)]
    for step in range(2*q+2):
        spend, ticks = (w,v) if step%2 == 0 else (a,t)
        if staged-spend < r:
            break
        staged -= spend
        clock += ticks
        if step%2 == 1:
            checkpoints.append((len(checkpoints),clock,staged-r))
    n,elapsed,rest = checkpoints[-1]
    return ("模型已算",n,elapsed,rest)

def report(worlds):
    values = tuple(formula(w) for w in worlds)
    if not values or None in values:
        return "缺证不闭合", None, None
    completed = [v[1] for v in values]
    elapsed = [v[2] for v in values]
    return "存在不进入情形" if any(v[0]=="不进入" for v in values) else "条件估计", (
        min(completed), max(completed)), (min(elapsed), max(elapsed))

def check(ok, why):
    if not ok:
        raise RuntimeError(why)

def main():
    a=World(25,4,3,2,4,2,2,3)
    b=World(17,5,2,1,3,1,4,2)
    c=World(5,3,2,1,2,1,3,3)
    d=World(4,3,2,1,2,1,3,3)
    e=World(8,3,2,1,2,1,3,3)
    anchors = ((a,("模型已算",3,17,0)),(b,("模型已算",2,13,2)),
               (c,("模型已算",0,1,0)),(d,("不进入",0,0,1)),
               (e,("模型已算",1,7,0)),
               (b._replace(capacity=None),None))
    for w, expected in anchors:
        check(formula(w)==event_replay(w)==expected, w)
    check(report([a,b])==("条件估计",(2,3),(13,17)), "联合情形")
    check(report([a,b,b._replace(wait=None)])==("缺证不闭合",None,None), "未闭合")
    check(report([a,d])==("存在不进入情形",(0,3),(0,17)), "不进入仍保留")
    check(report([])==("缺证不闭合",None,None), "空范围")
    qmin,qmax=sorted(w.capacity-w.reserve-w.startup for w in (a,b))
    cmin,cmax=sorted(w.wait+w.active for w in (a,b))
    check((qmin//cmax,qmax//cmin)==(1,4), "矩形外界")
    count=0
    for row in product(range(13),range(4),range(4),range(1,4),range(1,4),range(3),range(1,3),range(1,3)):
        w=World(*row)
        check(formula(w)==event_replay(w),w)
        count+=1
    check(count==22464,count)
    print(f"6 单情形锚点、5 汇总锚点、{count} 格公式与离线事件枚举一致。")
    print("联合: 2–3 轮、13–17 刻；独立矩形: 1–4 轮外界。未知仍为空，无硬件结论。")

if __name__ == "__main__":
    main()
