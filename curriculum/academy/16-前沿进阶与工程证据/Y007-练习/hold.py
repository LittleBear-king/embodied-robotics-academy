from itertools import product

# 动作记录：(段，生效，可见，失效，符号)；反馈：(段，测量，可见，符号)。
A=("甲",2,3,5,"左令")
B=("甲",4,6,8,"右令")
C=("甲",4,6,8,"另令")
D=("乙",2,2,9,"乙令")
P=("甲",1,4,"低")
Q=("甲",3,3,"高")
R=("甲",3,5,"分歧")
S=("乙",4,4,"乙态")
# 截止时已经能看到的覆盖声明，以查询格为上界。独立于是否见到了某条有效动作。
W=("甲",4,6)

def selected(actions,feedback,cover,query,decision,freshness):
    if cover is None or cover[0]!="甲" or cover[1]<query or cover[2]>decision:
        action=("覆盖待证",)
    else:
        known=[(start,end,x) for domain,start,seen,end,x in actions if
               domain=="甲" and start<=query and seen<=decision]
        if not known:
            action=("无匹配生效记录",)
        else:
            newest=max(row[0] for row in known)
            distinct={(end,x) for start,end,x in known if start==newest}
            if len(distinct)>1:
                action=("同刻冲突",)
            else:
                end,x=distinct.pop()
                action=("声明有效",x,newest) if query<end else ("声明已过期",)
    matching=[(time,x) for domain,time,seen,x in feedback if
              domain=="甲" and time<=query and seen<=decision]
    if not matching:
        state=("无合格样本",)
    else:
        at=max(i for i,_ in matching)
        values={x for i,x in matching if at==i}
        if len(values)>1:
            state=("同刻冲突",)
        else:
            age=query-at
            state=("合格样本" if age<=freshness else "过陈样本",values.pop(),at,age)
    return action,state

def simulated(actions,feedback,cover,query,decision,freshness):
    accepted={}
    samples={}
    for tick in range(query+1):
        at_tick=set((x,stop) for domain,start,seen,stop,x in actions
                    if domain=="甲" and start==tick and seen<=decision)
        if at_tick:
            accepted={tick:at_tick}
        read=set(x for domain,time,seen,x in feedback
                 if domain=="甲" and time==tick and seen<=decision)
        if read:
            samples={tick:read}
    if not (cover is not None and (cover[0],decision>=cover[2],query in range(cover[1]+1))==("甲",True,True)):
        first=("覆盖待证",)
    elif not accepted:
        first=("无匹配生效记录",)
    else:
        start,records=next(iter(accepted.items()))
        if len(records)!=1:
            first=("同刻冲突",)
        else:
            symbol,stop=next(iter(records))
            first=("声明有效",symbol,start) if query in range(start,stop) else ("声明已过期",)
    if not samples:
        second=("无合格样本",)
    else:
        tick,values=next(iter(samples.items()))
        if len(values)>1:
            second=("同刻冲突",)
        else:
            label="合格样本" if query in range(tick,tick+freshness+1) else "过陈样本"
            second=(label,next(iter(values)),tick,query-tick)
    return first,second

def eq(val,label):
    if not val:
        raise RuntimeError(label)

def main():
    base=(A,B); fb=(P,Q)
    extended=("甲",8,6)
    examples=[
      (base,fb,W,4,6,1,(("声明有效","右令",4),("合格样本","高",3,1))),
      (base,fb,W,4,4,1,(("覆盖待证",),("合格样本","高",3,1))),
      (base,fb,extended,8,8,1,(("声明已过期",),("过陈样本","高",3,5))),
      (base,fb,W,1,6,1,(("无匹配生效记录",),("合格样本","低",1,0))),
      (base+(C,),fb+(R,),W,4,6,1,(("同刻冲突",),("同刻冲突",))),
      ((D,), (S,),W,4,6,1,(("无匹配生效记录",),("无合格样本",))),
      (base,(),W,4,6,1,(("声明有效","右令",4),("无合格样本",))),
      ((),fb,None,4,6,0,(("覆盖待证",),("过陈样本","高",3,1))),
    ]
    for *inputs,want in examples:
        eq(selected(*inputs)==simulated(*inputs)==want,inputs)
    count=0
    for a,f,w,q,d,age in product(
        ((),(A,),base,base+(C,),(D,)),((),(P,),fb,fb+(R,),(S,)),
        (None,W,extended,("乙",8,2)),range(9),range(9),range(3)
    ):
        eq(selected(a,f,w,q,d,age)==simulated(a,f,w,q,d,age),(a,f,w,q,d,age))
        count+=1
    eq(count==24300,count)
    print(f"8 手算锚点、{count} 组筛选最大事件与逐格重放独立一致。")
    print("动作声明≠反馈；迟到旧样本不抢新样本；样本保持≠物理未变化。纯合成。")

if __name__ == "__main__":
    main()
