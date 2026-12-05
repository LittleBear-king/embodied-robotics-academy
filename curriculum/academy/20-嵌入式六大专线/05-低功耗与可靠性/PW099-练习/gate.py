from itertools import product

VERDICTS = "YNUC"
TERMS = ("配对", "窗口", "止步", "见证", "当期会签")
WORDS = {"N": "明确阻断", "U": "待证冻结", "C": "证据冲突"}

def gate(row):
    if len(row) != len(TERMS) or any(code not in VERDICTS for code in row):
        raise ValueError("不属于题设")
    reasons = tuple((name, WORDS[code]) for name, code in zip(TERMS, row) if code != "Y")
    for code in "CNU":
        if code in row:
            return WORDS[code], reasons
    return "可提交人工评审", reasons

def independent(row):
    positive = {n for n,c in zip(TERMS,row) if c in "YC"}
    negative = {n for n,c in zip(TERMS,row) if c in "NC"}
    conflict = positive & negative
    blocked = negative - positive
    pending = set(TERMS) - (positive | negative)
    status = ("证据冲突" if conflict else "明确阻断" if blocked else
              "待证冻结" if pending else "可提交人工评审")
    reasons = [(n,s) for names,s in [(conflict,"证据冲突"),(blocked,"明确阻断"),
                                     (pending,"待证冻结")] for n in names]
    return status, tuple(sorted(reasons, key=lambda item: TERMS.index(item[0])))

def compatibility(scope, generation):
    supported = {("甲新","乙原","纸验一",2), ("甲另","乙另","纸验一",2)}
    banned = {("甲新","乙另","纸验一",2)}
    key = (*scope,generation)
    if key in banned:
        return "N"
    return "Y" if key in supported else "U"

def check(value, description):
    if not value:
        raise RuntimeError(description)

def main():
    manual = {"YYYYY":"可提交人工评审", "NYYYY":"明确阻断",
              "YUYYY":"待证冻结", "YYCYY":"证据冲突",
              "NYYCU":"证据冲突", "YYNNU":"明确阻断"}
    for row,state in manual.items():
        check(gate(row)[0] == state, row)
    pairs = [
        (("甲新","乙原","纸验一"),2,"Y"), (("甲新","乙另","纸验一"),2,"N"),
        (("甲另","乙原","纸验一"),2,"U"), (("甲新","乙原","纸验二"),2,"U"),
        (("甲新","乙原","纸验一"),1,"U")]
    for scope,revision,value in pairs:
        check(compatibility(scope,revision)==value, scope)
    check(gate("NYYCU")[1] == (("配对","明确阻断"),("见证","证据冲突"),("当期会签","待证冻结")), "全理由")
    counts = {}
    for row in product(VERDICTS,repeat=len(TERMS)):
        result = gate(row)
        check(result == independent(row), row)
        counts[result[0]] = counts.get(result[0],0) + 1
    check(counts == {"可提交人工评审":1,"待证冻结":31,"明确阻断":211,"证据冲突":781}, counts)
    print("6 状态锚点、5 作用域锚点、1 全理由锚点；1024 矩阵格独立一致。")
    print("可送审 1，待证 31，阻断 211，冲突 781；无设备与启测权限。")

if __name__ == "__main__":
    main()
