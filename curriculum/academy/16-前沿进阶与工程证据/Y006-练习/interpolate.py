from itertools import product
from fractions import Fraction

def corridor(t0,x0,t1,x1,query,step_limit):
    if t0>=t1 or step_limit<0:
        return "题设非法",None,None
    if not t0<=query<=t1:
        return "不外推",None,None
    l=query-t0
    r=t1-query
    lo=max(x0-step_limit*l,x1-step_limit*r)
    hi=min(x0+step_limit*l,x1+step_limit*r)
    if lo>hi:
        return "模型不相容",None,None
    line=Fraction(r*x0+l*x1,l+r)
    return "有界估计",(lo,hi),line

def worlds_span(x0,x1,duration,query,slope):
    # 动态枚举可达路径，不使用三角界、线性插值或边界公式。
    states={(x0,x0 if query==0 else None)}
    for tick in range(1,duration+1):
        following=set()
        for position,witness in states:
            for delta in range(-slope,slope+1):
                value=position+delta
                following.add((value,value if tick==query else witness))
        states=following
    exact={mid for end,mid in states if end==x1}
    return exact

def qualified(left,right,query,limit,mode,cutoff):
    t0,x0,seen0,seg0=left
    t1,x1,seen1,seg1=right
    if seg0!=seg1 or None in (*left,*right):
        return "证据缺失或跨段",None,None
    if mode=="在线" and (cutoff is None or max(seen0,seen1)>cutoff):
        return "截止未齐",None,None
    return corridor(t0,x0,t1,x1,query,limit)

def check(ok,label):
    if not ok:
        raise RuntimeError(label)

def main():
    manual=[
        ((0,0,4,0,2,1), ("有界估计",(-2,2),0)),
        ((0,0,4,4,2,1), ("有界估计",(2,2),2)),
        ((0,0,4,5,2,1), ("模型不相容",None,None)),
        ((0,0,4,1,2,1), ("有界估计",(-1,2),Fraction(1,2))),
        ((0,0,4,1,0,1), ("有界估计",(0,0),0)),
        ((0,0,4,1,5,1), ("不外推",None,None)),
        ((0,0,0,1,0,1), ("题设非法",None,None)),
    ]
    for data,expected in manual:
        check(corridor(*data)==expected,data)
    a=(0,0,1,"段甲"); b=(4,0,6,"段甲")
    check(qualified(a,b,2,1,"在线",2)[0]=="截止未齐","在线泄漏")
    check(qualified(a,b,2,1,"离线",None)[1]==(-2,2),"离线题设")
    check(qualified(a,b,2,1,"在线",6)[1]==(-2,2),"截止等号")
    check(qualified(a,(*b[:3],"段乙"),2,1,"离线",None)[0]=="证据缺失或跨段","断点")
    check(qualified(a,(4,None,6,"段甲"),2,1,"离线",None)[0]=="证据缺失或跨段","缺值")
    count=0
    for (x0,x1),duration,slope in product(product(range(-3,4),repeat=2),range(1,6),range(3)):
        for query in range(duration+1):
            state,bounds,line=corridor(0,x0,duration,x1,query,slope)
            actual=worlds_span(x0,x1,duration,query,slope)
            predicted=set(range(bounds[0],bounds[1]+1)) if bounds is not None else set()
            check(actual==predicted and bool(actual)==(state=="有界估计"),(x0,x1,duration,slope,query))
            if actual:
                check(min(actual)<=line<=max(actual),"直线选值在界内")
            count+=1
    check(count==2940,count)
    print(f"12 纸面锚点、{count} 个整数括界题：斜率交集与逐步可达集合一致。")
    print("两端均零，中点直线零但可达[-2,2]；离线可估不等于在线已知。")

if __name__ == "__main__":
    main()
