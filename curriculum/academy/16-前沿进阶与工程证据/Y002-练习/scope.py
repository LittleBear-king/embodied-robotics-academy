from itertools import product

ATOMS = (("整形","课程","内组","隔离格"), ("训练","课程","内组","隔离格"),
         ("分发","读本","公开","成品格"))
CODES = "ADUCT"
NODES = ("源","裁剪","标注","表")
PARENTS = {"源": (), "裁剪": ("源",), "标注": ("源",), "表": ("裁剪","标注")}
# 独立列在固定的教学钻石图上预先人工找出的路径，不由边表构造。
PATHS = (("表","裁剪","源"), ("表","标注","源"))
PRIORITY = "CDTU"

def collect(node, scope, table):
    local = table.get((node,scope), "U")
    found = {(node,local)} if local != "A" else set()
    for parent in PARENTS[node]:
        found |= collect(parent,scope,table)
    return found

def route_gate(scope, table):
    reasons = collect("表",scope,table)
    summary = next((c for c in PRIORITY if any(flag==c for _,flag in reasons)), "A")
    return summary, frozenset(reasons)

def independent(scope, table):
    groups = {code:set() for code in CODES}
    for path in PATHS:
        for node in path:
            groups[table.get((node,scope),"U")].add(node)
    if groups["C"]:
        state="C"
    elif groups["D"]:
        state="D"
    elif groups["T"]:
        state="T"
    elif len(groups["A"])==4:
        state="A"
    else:
        state="U"
    return state, frozenset((node,c) for c in "DUTC" for node in groups[c])

def check(ok, label):
    if not ok:
        raise RuntimeError(label)

def pack(scope, row):
    return {(node,scope):c for node,c in zip(NODES,row) if c!="U"}

def main():
    train=ATOMS[1]; publish=ATOMS[2]
    manually = {
        "AAAA": ("A",set()), "ADAA": ("D",{("裁剪","D")}),
        "UAAA": ("U",{("源","U")}),
        "AATA": ("T",{("标注","T")}), "CAAA": ("C",{("源","C")}),
        "UDTC": ("C",{("源","U"),("裁剪","D"),("标注","T"),("表","C")}),
    }
    for row,expected in manually.items():
        check(route_gate(train,pack(train,row))==independent(train,pack(train,row))==expected,row)
    joined = pack(train,"AAAA") | pack(publish,"AUAA")
    check(route_gate(train,joined)[0]=="A" and route_gate(publish,joined)[0]=="U","训练非发布")
    fake=("训练","读本","公开","隔离格")
    check(route_gate(fake,joined)[0]=="U","不得拼接轴")
    count=0
    for scope,row in product(ATOMS,product(CODES,repeat=4)):
        table=pack(scope,row)
        check(route_gate(scope,table)==independent(scope,table),(scope,row))
        count+=1
    check(count==1875,count)
    print("6 手算锚点、2 用途隔离锚点；1875 组递归合并与固定路径独立复算一致。")
    print("通过仅指虚构范围与条件匹配，不表示对真实资料取得许可或已分发。")

if __name__ == "__main__":
    main()
