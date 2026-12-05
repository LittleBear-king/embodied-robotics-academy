from fractions import Fraction
from itertools import product

def normalize(value,kind,unit,version,span_ms=None):
    # 只接收课堂定义的一维相对位移；输出统一为毫米。
    if version!="课二":
        return "版本不匹配",None
    v=Fraction(value)
    if kind=="每步位移" and unit in ("毫米","米"):
        return "有量",v*(1 if unit=="毫米" else 1000)
    if kind=="速率" and unit=="米每秒":
        if span_ms is None or span_ms<=0:
            return "缺少正时间窗",None
        return "有量",v*span_ms
    if kind=="归一化位移" and unit=="纯数":
        return ("有量",20*v) if -1<=v<=1 else ("归一化越界",None)
    return "量类或单位不符",None

def codec(mm):
    # 整数代码 q 对应 1+2q 毫米，q=-5..5；先判物理范围，再量化。
    if mm < -9 or mm > 11:
        return "范围拒绝",None,None
    ratio=(mm-1)/2
    lo=ratio.numerator//ratio.denominator
    q=lo+int(ratio-lo>Fraction(1,2))
    return "编码",q,1+2*q

def independent(mm):
    points=tuple((q,1+2*q) for q in range(-5,6))
    if not any(level<=mm for _,level in points) or not any(mm<=level for _,level in points):
        return "范围拒绝",None,None
    q,x=min(points,key=lambda row:(abs(mm-row[1]),row[0]))
    return "编码",q,x

def check(ok,label):
    if not ok:
        raise RuntimeError(label)

def main():
    inputs=(
      ((6,"每步位移","毫米","课二"),("有量",6)),
      ((Fraction(3,500),"每步位移","米","课二"),("有量",6)),
      ((2,"速率","米每秒","课二",5),("有量",10)),
      ((2,"速率","米每秒","课二",None),("缺少正时间窗",None)),
      ((Fraction(3,10),"归一化位移","纯数","课二"),("有量",6)),
      ((2,"归一化位移","纯数","课二"),("归一化越界",None)),
      ((6,"绝对位置","毫米","课二"),("量类或单位不符",None)),
      ((6,"每步位移","毫米","课一"),("版本不匹配",None)),
    )
    for args,want in inputs:
        check(normalize(*args)==want,args)
    for x,want in ((6,("编码",2,5)),(-6,("编码",-4,-7)),(-9,("编码",-5,-9)),
                   (11,("编码",5,11)),(Fraction(45,4),("范围拒绝",None,None))):
        check(codec(Fraction(x))==independent(Fraction(x))==want,x)
    steps=0
    for n in range(-96,97):
        mm=Fraction(n,8)
        a=codec(mm)
        check(a==independent(mm),mm)
        if a[0]=="编码":
            check(abs(mm-a[2])<=1,mm)
        steps+=1
    cases=0
    for v,dt in product((Fraction(a,8) for a in range(-12,13)),range(1,9)):
        got=normalize(v,"速率","米每秒","课二",dt)
        ref=v*Fraction(dt,1000)*1000
        check(got==("有量",ref) and codec(ref)==independent(ref),(v,dt))
        cases+=1
    check((steps,cases)==(193,200),(steps,cases))
    print(f"13 手算锚点、{steps} 组量化格、{cases} 组速率时间格独立一致。")
    print("6毫米=3/500米=同版本归一化3/10；位置绝对值不同于每步位移；纯合成。")

if __name__=="__main__":
    main()
