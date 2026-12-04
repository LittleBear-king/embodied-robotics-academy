"""Synthetic name-span false-deletion exercise; never scans files or real people."""
import json,re
from fractions import Fraction as F
CASES=(
 ("a","联系人：甲星；故障复现", "甲星"),
 ("b","记录员：乙云；回报完成", "乙云"),
 ("c","命名空间：甲星；初始化", None),
 ("d","模块：乙云；对照通过", None),
 ("e","负责人：丙月；待核对", "丙月"),
 ("f","参与者：丁河；已确认", "丁河"),
 ("g","联系人：待定；任务未领", None),
 ("h","代号：丁河；等待更新", None),
 ("i","设备状态：等待", None),
)
def expected(text,name):
    if name is None:return set()
    i=text.index(name); return set(range(i,i+len(name)))
def detect(text,policy):
    expr={"dictionary":r"甲星|乙云|丙月|丁河", "context":r"(?<=联系人：)[^；]+|(?<=记录员：)[^；]+|(?<=负责人：)[^；]+"}[policy]
    return {i for m in re.finditer(expr,text) for i in range(*m.span())}
def audit(cases,policy):
    details=[];tp=fp=fn=0
    for doc,text,name in cases:
        a,b=expected(text,name),detect(text,policy)
        x,y,z=len(a&b),len(b-a),len(a-b)
        tp+=x;fp+=y;fn+=z
        details.append(dict(id=doc,fp=y,fn=z,redacted="".join("□" if i in b else c for i,c in enumerate(text))))
    ratio=lambda a,b:str(F(a,b)) if b else None
    return dict(tp=tp,fp=fp,fn=fn,precision=ratio(tp,tp+fp),recall=ratio(tp,tp+fn),cases=details)
if __name__=="__main__":
    print(json.dumps({p:audit(CASES,p) for p in ("dictionary","context")},ensure_ascii=False,indent=2))
