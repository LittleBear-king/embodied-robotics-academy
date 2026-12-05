from itertools import product

KEYS=("来源范围","量与表示","坐标见证","当期可读","离面见证")
NEEDS={"解释":KEYS[:3],"标注预审":KEYS[:4],"离面复核":KEYS}
V="二"

def audit(role,epoch,records):
    outcomes=[]
    for key in NEEDS[role]:
        support={pol for v,r,k,pol in records if (v,r,k)==(epoch,role,key)}
        if support=={"+","-"}:
            outcomes.append((key,"冲突"))
        elif support=={"-"}:
            outcomes.append((key,"否定"))
        elif support!={"+"}:
            outcomes.append((key,"待证"))
    state=next((s for s in ("冲突","否定","待证") if any(x==s for _,x in outcomes)),"可提交专题人工复核")
    return state,tuple(outcomes)

def independent(role,epoch,records):
    # 全局先算同版本/同角色的位掩码，独立求正反证据交、差与补。
    target={"解释":0b00111,"标注预审":0b01111,"离面复核":0b11111}[role]
    yes=no=0
    for v,r,key,pol in records:
        if v!=epoch or r!=role:
            continue
        bit=1<<KEYS.index(key)
        if pol=="+":
            yes|=bit
        else:
            no|=bit
    overlap=target&yes&no
    blocked=target&no&~yes
    open_items=target&~(yes|no)
    if overlap:
        label="冲突"
    elif blocked:
        label="否定"
    elif open_items:
        label="待证"
    else:
        label="可提交专题人工复核"
    reasons=[]
    for i,key in enumerate(KEYS):
        bit=1<<i
        for state,mask in (("冲突",overlap),("否定",blocked),("待证",open_items)):
            if bit&mask:
                reasons.append((key,state))
    return label,tuple(reasons)

def make(role,states,version=V):
    return [(version,role,k,pol) for k,seq in zip(KEYS,states) for pol in seq]

def check(ok,label):
    if not ok:
        raise RuntimeError(label)

def main():
    anchors=[
      ("解释",("+","+","+","",""),"可提交专题人工复核",()),
      ("标注预审",("+","+","+","",""),"待证",(("当期可读","待证"),)),
      ("离面复核",("+","+","+","+",""),"待证",(("离面见证","待证"),)),
      ("离面复核",("+","+","+","+","+"),"可提交专题人工复核",()),
      ("标注预审",("-","+","+-","",""),"冲突",(("来源范围","否定"),("坐标见证","冲突"),("当期可读","待证"))),
      ("解释",("+","-","+","+","+"),"否定",(("量与表示","否定"),)),
    ]
    for role,states,label,reasons in anchors:
        rec=make(role,states)
        check(audit(role,V,rec)==independent(role,V,rec)==(label,reasons),role)
    scope=make("解释",("+","+","+","+","+"),"一")+make("离面复核",("+","+","+","+","+"))
    check(audit("解释",V,scope)==independent("解释",V,scope)==
          ("待证",tuple((key,"待证") for key in KEYS[:3])),"不得跨版次/用途继承")
    n=0
    for role,states in product(NEEDS,product(("","+","-","+-"),repeat=5)):
        rec=make(role,states)+[row for row in scope if (row[0],row[1])!=(V,role)]
        check(audit(role,V,rec)==independent(role,V,rec),(role,states))
        n+=1
    check(n==3072,n)
    print(f"7 手算锚点，{n} 组串联分类与正反位掩码独立一致。")
    print("只支持虚构专题人工复核，范围严格绑定版本与用途；不获运行、训练或发布许可。")

if __name__=="__main__":
    main()
