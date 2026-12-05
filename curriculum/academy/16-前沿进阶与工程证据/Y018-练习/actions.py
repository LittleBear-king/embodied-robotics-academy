from fractions import Fraction as F
from itertools import product

# 槽顺序：世界横向相对长度、世界纵向相对长度、指间绝对距、偏航相对角。
# 这些是虚构元组的文本编码，不返回硬件可执行命令。
MAP={
 "甲二":((0,1,0,-4,4),(1,1,0,-4,4),(2,1,0,3,11)),
 "乙二":((2,-8,11,0,1),(1,-2,0,-4,4)),
 "丙二":((0,1,0,-4,4),(3,90,0,-1,1)),
}

def convert(kind,values):
    if kind not in MAP:
        return "未知版本",()
    mapping=MAP[kind]
    if len(values)!=len(mapping):
        return "形状错误",()
    slots=[("无此槽",None)]*4
    for raw,(target,scale,bias,lo,hi) in zip(values,mapping):
        if raw is None:
            slots[target]=("缺证",None)
        elif not lo<=raw<=hi:
            slots[target]=("越界",None)
        else:
            slots[target]=("有证值",raw*scale+bias)
    return "纸面映射",tuple(slots)

def independent(kind,values):
    vacant=("无此槽",None)
    def slot(raw,low,high,expr):
        if raw is None:
            return ("缺证",None)
        if raw<low or raw>high:
            return ("越界",None)
        return ("有证值",expr(raw))
    if kind=="甲二":
        if len(values)!=3: return "形状错误",()
        x,y,g=values
        return "纸面映射",(slot(x,-4,4,lambda a:a),slot(y,-4,4,lambda a:a),
                           slot(g,3,11,lambda a:a),vacant)
    if kind=="乙二":
        if len(values)!=2: return "形状错误",()
        close,back_y=values
        return "纸面映射",(vacant,slot(back_y,-4,4,lambda a:-(a+a)),
                           slot(close,0,1,lambda a:3+8*(1-a)),vacant)
    if kind=="丙二":
        if len(values)!=2: return "形状错误",()
        x,yaw=values
        return "纸面映射",(slot(x,-4,4,lambda a:a),vacant,vacant,
                            slot(yaw,-1,1,lambda a:a*360/4))
    return "未知版本",()

def check(ok,label):
    if not ok:
        raise RuntimeError(label)

def main():
    N=("无此槽",None); U=("缺证",None); D=("越界",None)
    def K(x): return ("有证值",x)
    anchors=(
      ("甲二",(2,-2,9),("纸面映射",(K(2),K(-2),K(9),N))),
      ("乙二",(F(1,4),1),("纸面映射",(N,K(-2),K(9),N))),
      ("丙二",(0,1),("纸面映射",(K(0),N,N,K(90)))),
      ("乙二",(None,0),("纸面映射",(N,K(0),U,N))),
      ("甲二",(0,5,0),("纸面映射",(K(0),D,D,N))),
      ("丙二",(0,),("形状错误",())),
      ("甲一",(2,-2,9),("未知版本",())),
      ("乙二",(1,None),("纸面映射",(N,U,K(3),N))),
    )
    for kind,values,want in anchors:
        check(convert(kind,values)==independent(kind,values)==want,(kind,values))
    position=(-5,-4,-1,0,1,4,None)
    width=(2,3,5,7,11,12,None)
    close=(-1,0,F(1,4),F(1,2),1,2,None)
    yaw=(-2,-1,F(-1,2),0,1,2,None)
    count=0
    for kind,axes in (("甲二",(position,position,width)),("乙二",(close,position)),
                      ("丙二",(position,yaw))):
        for val in product(*axes):
            check(convert(kind,val)==independent(kind,val),(kind,val))
            count+=1
    check(count==441,count)
    print(f"8 合成锚点、{count} 编码行逐槽独立一致；保留无此槽、缺证、真实零、越界。")
    print("两维不等义；乙的闭向四分之一转为宽9，丙第二维为角。未运行任何实际动作。")

if __name__=="__main__":
    main()
