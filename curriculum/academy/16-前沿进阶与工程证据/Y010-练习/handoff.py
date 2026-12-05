from itertools import product
from collections import Counter

NAMES=("作用域","身份","物理配对","目标证据","可用")
ROLE=("在线输入","事后标签")

def decision(role,base,visible):
    if role not in ROLE or len(base)!=4 or any(x not in "ADU" for x in base):
        raise ValueError("不属于题设")
    available={
      "早":"A", "晚":"D" if role=="在线输入" else "A", "未知":"U"
    }[visible]
    pairs=tuple((n,c) for n,c in zip(NAMES,(*base,available)) if c!="A")
    badges=tuple(v for _,v in pairs)
    return ("阻断" if "D" in badges else "待证" if "U" in badges else "题设通过"),pairs

def independent(role,base,visible):
    # 独立表达：早可用仅一状态，事后可用另容许晚；保留正反事实的集合。
    truth={
      "在线输入":({ "早" },{ "晚" }),
      "事后标签":({ "早","晚" },set())
    }
    yes,no=truth[role]
    positive={n for i,n in enumerate(NAMES[:-1]) if base[i]=="A"}
    negative={n for i,n in enumerate(NAMES[:-1]) if base[i]=="D"}
    if visible in yes:
        positive.add("可用")
    if visible in no:
        negative.add("可用")
    missing=set(NAMES)-positive-negative
    reasons=tuple((n,"U" if n in missing else "D")
                  for n in NAMES if n not in positive)
    return ("题设通过" if len(positive)==5 else "阻断" if negative else "待证"),reasons

def check(ok,label):
    if not ok:
        raise RuntimeError(label)

def main():
    fixtures=(
      ("AAAA","早",("题设通过","题设通过")),
      ("AAAA","晚",("阻断","题设通过")),
      ("AAUA","早",("待证","待证")),
      ("DAAU","早",("阻断","阻断")),
      ("ADAA","早",("阻断","阻断")),
      ("AAAA","未知",("待证","待证")),
    )
    counts=[Counter(),Counter()]
    for base,when,expect in fixtures:
        for i,role in enumerate(ROLE):
            h=decision(role,base,when)
            check(h==independent(role,base,when) and h[0]==expect[i],(role,base,when))
            counts[i][h[0]]+=1
    check(counts==[{"题设通过":1,"待证":2,"阻断":3},{"题设通过":2,"待证":2,"阻断":2}],counts)
    check(decision("在线输入","DAAU","早")[1]==(("作用域","D"),("目标证据","U")),"完整理由")
    n=0
    for role,base,seen in product(ROLE,product("ADU",repeat=4),("早","晚","未知")):
        check(decision(role,base,seen)==independent(role,base,seen),(role,base,seen))
        n+=1
    check(n==486,n)
    print(f"12 行角色锚点、1 全理由锚点，{n} 格串联门与正反证据集合独立一致。")
    print("在线通过/待证/阻断=1/2/3；事后=2/2/2；均为虚构交接，不授发布或使用许可。")

if __name__ == "__main__":
    main()
