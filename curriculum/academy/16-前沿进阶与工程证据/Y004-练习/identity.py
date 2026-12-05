from itertools import product

A=("甲会话","左流","初段",7)
B=("甲会话","左流","新段",7)
C=("甲会话","右流","初段",7)
D=("乙会话","左流","初段",7)
ROOT=("原视图","版一")
CROP=("裁视图","版一")
LATER=("裁视图","版二")

def group(rows):
    asset={}
    ancestry={}
    unknown=[]
    for i,(capture,representation,fingerprint) in enumerate(rows):
        if capture is None or representation is None or fingerprint is None:
            unknown.append(i)
            continue
        asset.setdefault((capture,representation),[]).append((i,fingerprint))
        ancestry.setdefault(capture,[]).append(i)
    coherent=[]
    conflict=[]
    for hits in asset.values():
        target=coherent if len({f for _,f in hits})==1 else conflict
        target.append(tuple(i for i,_ in hits))
    return tuple(sorted(coherent)),tuple(sorted(conflict)),tuple(unknown),tuple(sorted(map(tuple,ancestry.values())))

def independent(rows):
    ok=tuple(None not in row for row in rows)
    coherent=set()
    conflict=set()
    ancestry=set()
    for i,(capture,rep,f) in enumerate(rows):
        if not ok[i]:
            continue
        # 独立定义：逐行比较两种同一性，再直接寻找相反见证。
        involved=tuple(j for j in range(len(rows)) if ok[j] and rows[j][0]==capture)
        matching=tuple(j for j in involved if rows[j][1]==rep)
        ancestry.add(involved)
        bucket=conflict if any(rows[j][2]!=f for j in matching) else coherent
        bucket.add(matching)
    return tuple(sorted(coherent)),tuple(sorted(conflict)),tuple(i for i,good in enumerate(ok) if not good),tuple(sorted(ancestry))

def require(value,label):
    if not value:
        raise RuntimeError(label)

def main():
    p=(A,ROOT,"同字")
    q=(A,ROOT,"异字")
    r=(B,ROOT,"同字")
    s=(A,CROP,"幼")
    t=(None,ROOT,"同字")
    u=(A,LATER,"幼")
    v=(A,ROOT,None)
    examples=(
        ((p,p),(((0,1),),(),(),((0,1),))),
        ((p,r),(((0,),(1,)),(),(),((0,),(1,)))),
        ((p,(C,ROOT,"同字"),(D,ROOT,"同字")),(((0,),(1,),(2,)),(),(),((0,),(1,),(2,)))),
        ((p,q,s),(((2,),),((0,1),),(),((0,1,2),))),
        ((p,t,v),(((0,),),(),(1,2),((0,),))),
        ((p,s,u),(((0,),(1,),(2,)),(),(),((0,1,2),))),
        ((t,t), ((),(),(0,1),())),
    )
    for inp,expected in examples:
        require(group(inp)==independent(inp)==expected,inp)
    count=0
    for inp in product((p,q,r,s,t,u,v),repeat=4):
        require(group(inp)==independent(inp),inp)
        count+=1
    require(count==2401,count)
    print(f"7 手算锚点、{count} 组合：分桶与逐对证据独立一致；虚构字符，无实际图像。")
    print("同内容可不同帧，同源可多表示，同表示且内容矛盾必须保留冲突。")

if __name__ == "__main__":
    main()
