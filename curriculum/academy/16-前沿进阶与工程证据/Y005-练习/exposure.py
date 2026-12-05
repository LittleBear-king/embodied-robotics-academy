from itertools import product

RIGHT=("帧甲","读出桥二","消费者可读")

def analytic(key,start,width,offsets,receipt,transition,decision):
    if key!=RIGHT or None in (start,width,offsets,receipt,transition,decision):
        return "缺证",()
    if width<=0 or not offsets:
        return "题设非法",()
    answers=[]
    for delta in sorted(set(offsets)):
        a=start+delta
        b=a+width
        if receipt<b:
            continue
        label="旧" if b<=transition else "新" if a>=transition else "混"
        answers.append((delta,label,receipt-b,receipt<=decision))
    return ("条件结果" if answers else "时间链不相容"),tuple(answers)

def independent(start,width,offsets,receipt,transition,decision):
    table=[]
    for delta in sorted(set(offsets)):
        cells=tuple(x+delta for x in range(start,start+width))
        # 整格右边界是可读性的最早可能证据；不调用区间判别式。
        ledger=tuple(range(max(cells)+1,receipt+1))
        if not ledger:
            continue
        classes={int(i>=transition) for i in cells}
        label={frozenset({0}):"旧",frozenset({1}):"新",frozenset({0,1}):"混"}[frozenset(classes)]
        table.append((delta,label,len(ledger)-1,not any(i>decision for i in ledger)))
    return tuple(table)

def choose(rows):
    # 逐世界求合取，决不拼接边际证据。
    return bool(rows) and all(label=="新" and known for _,label,_,known in rows)

def check(ok, label):
    if not ok:
        raise RuntimeError(label)

def main():
    examples=[
        ((2,2,(0,),8,4,8),("条件结果",((0,"旧",4,True),))),
        ((4,2,(0,),8,4,8),("条件结果",((0,"新",2,True),))),
        ((3,2,(0,),8,4,8),("条件结果",((0,"混",3,True),))),
        ((2,2,(0,1,2),8,4,7),("条件结果",((0,"旧",4,False),(1,"混",3,False),(2,"新",2,False)))),
        ((4,2,(0,),5,4,8),("时间链不相容",())),
        ((4,2,(0,),6,4,6),("条件结果",((0,"新",0,True),))),
        ((4,2,(0,1),6,4,6),("条件结果",((0,"新",0,True),))),
    ]
    for values,expected in examples:
        got=analytic(RIGHT,*values)
        check(got==expected and got[1]==independent(*values),values)
    check(analytic(("帧乙",*RIGHT[1:]),*examples[0][0])==("缺证",()),"帧不符")
    check(analytic(RIGHT,2,2,(0,),None,4,8)==("缺证",()),"只有曝光")
    check(analytic(RIGHT,2,0,(0,),8,4,8)==("题设非法",()),"零窗口")
    count=0
    for values in product(range(5),range(1,4),((0,),(1,),(0,1),(0,1,2)),range(8),range(6),range(8)):
        got=analytic(RIGHT,*values)
        ref=independent(*values)
        check(got[1]==ref and (got[0]=="条件结果")==bool(ref),values)
        check(choose(got[1])==(bool(ref) and { (label,ok) for _,label,_,ok in ref }=={("新",True)}),"用途")
        count+=1
    check(count==23040,count)
    print(f"10 锚点、{count} 组合：半开区间与逐格观察账独立一致。")
    print("同接收标记 8 可为旧、混、新；新不等于截止时可用，纯合成。")

if __name__ == "__main__":
    main()
