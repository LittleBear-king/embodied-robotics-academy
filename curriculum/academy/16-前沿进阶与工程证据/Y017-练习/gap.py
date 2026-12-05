from fractions import Fraction as F
from itertools import product

def geometry(left,right):
    return 3+left+right,F(1+right-left)/2

def coordinates(left,right):
    return -1-left,2+right

def by_coordinates(left,right):
    a,b=coordinates(left,right)
    return b-a,F(a+b)/2

def translate(kind,value,revision):
    if revision!="合成二":
        return "版本不匹配",None
    x=F(value)
    if kind=="对称单侧毫米":
        travel=x
    elif kind=="指间距毫米":
        travel=(x-3)/2
    elif kind in ("开合正向比例","闭合正向比例"):
        if not 0<=x<=1:
            return "比例越界",None
        travel=4*(x if kind=="开合正向比例" else 1-x)
    else:
        return "量类不匹配",None
    return ("纸面等值",travel) if 0<=travel<=4 else ("模型越界",None)

def independent_gaps(gap):
    # 只枚举有限图上的两个已知内表面坐标，不用求和解关节。
    return frozenset((-1-a,b-2) for a,b in product(range(-5,0),range(2,7)) if b-a==gap)

def inverse_grid(gap):
    return frozenset((l,r) for l,r in product(range(5),repeat=2) if geometry(l,r)[0]==gap)

def check(ok,label):
    if not ok:
        raise RuntimeError(label)

def main():
    cases=(
      ("对称单侧毫米",2,"合成二",("纸面等值",2)),
      ("指间距毫米",7,"合成二",("纸面等值",2)),
      ("开合正向比例",F(1,4),"合成二",("纸面等值",1)),
      ("闭合正向比例",F(1,4),"合成二",("纸面等值",3)),
      ("指间距毫米",8,"合成二",("纸面等值",F(5,2))),
      ("指间距毫米",0,"合成二",("模型越界",None)),
      ("开合正向比例",2,"合成二",("比例越界",None)),
      ("执行器码",7,"合成二",("量类不匹配",None)),
      ("指间距毫米",7,"合成一",("版本不匹配",None)),
    )
    for kind,x,rev,want in cases:
        check(translate(kind,x,rev)==want,(kind,x,rev))
    check(geometry(0,4)==(7,F(5,2)) and geometry(4,0)==(7,-F(3,2)),"同宽不同中心")
    check(geometry(2,2)==(7,F(1,2)),"对称中心未在零")
    check(len(inverse_grid(7))==5,"同宽多解")
    check(not any(geometry(n,n)[0]==8 for n in range(5)),"对称有限格未达")
    count=0
    for l,r in product((F(i,8) for i in range(33)),repeat=2):
        check(geometry(l,r)==by_coordinates(l,r),(l,r))
        count+=1
    checks=0
    for x in (F(i,4) for i in range(-4,49)):
        check(inverse_grid(x)==independent_gaps(x),x)
        checks+=1
    check((count,checks)==(1089,53),"组合数")
    print(f"13 合成锚点、{count} 组显式坐标/差和、{checks} 个反向候选独立一致。")
    print("同宽7可有不同中心；开合1/4与闭合1/4不同；模型值不等于实测或执行。")

if __name__=="__main__":
    main()
