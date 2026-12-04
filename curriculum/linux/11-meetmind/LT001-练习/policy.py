"""教学用的离线状态模型。只运行人工合成的内存对象，无文件或网络 I/O。"""
from dataclasses import dataclass
from types import MappingProxyType
from itertools import product

RULE = MappingProxyType({
    "主持": frozenset(("议程", "发言", "回听", "导出")),
    "成员": frozenset(("议程", "发言", "回听")),
    "访客": frozenset(("议程",)),
})
ACTIVE = ("议程", "发言", "回听", "导出")
RECORD = ("回听", "导出")

@dataclass
class Seat:
    role: str
    inside: bool = True
    epoch: int = 1

@dataclass(frozen=True)
class Intent:
    subject: str
    room: str
    action: str
    epoch: int
    revision: int

class Room:
    def __init__(self):
        self.room = "纸房间甲"
        self.seats = {s: Seat(r) for s,r in zip(("甲","乙","丙"), RULE)}
        # 只模拟包含甲、乙的单段合成录制，不申请访问任何真实材料。
        self.consent = {s: set(RECORD) for s in ("甲","乙")}
        self.revision = 1

    def intent(self, subject, action):
        return Intent(subject, self.room, action, self.seats[subject].epoch, self.revision)

    def decide(self, q):
        s = self.seats.get(q.subject)
        if q.room != self.room or not s: return "范围不符"
        if not s.inside: return "已经离会"
        if q.epoch != s.epoch: return "旧席位"
        if q.action not in RULE.get(s.role, ()): return "角色不符"
        if q.action in RECORD:
            if q.revision != self.revision: return "旧素材版本"
            if not all(q.action in a for a in self.consent.values()): return "缺少用途许可"
        return "允许"

    def leave(self, subject):
        self.seats[subject].inside = False
        self.seats[subject].epoch += 1

    def withdraw(self, subject, purpose):
        if purpose in self.consent[subject]:
            self.consent[subject].remove(purpose)
            self.revision += 1

def run():
    from dataclasses import replace
    r=Room()
    truth={"甲":(True,True,True,True),"乙":(True,True,True,False),"丙":(True,False,False,False)}
    def check(label,actual,expected):
        if actual != expected: raise AssertionError(f"{label}: {actual!r} != {expected!r}")
        print(f"通过 | {label} | {actual}")
    for s,i in product(truth, range(4)):
        a=ACTIVE[i]
        check(s+a,r.decide(r.intent(s,a))=="允许",truth[s][i])
    old=r.intent("乙","回听");r.leave("乙")
    check("离会拒绝旧请求",r.decide(old),"已经离会")
    r.seats["乙"].inside=True
    check("重入不复活旧请求",r.decide(old),"旧席位")
    check("重新创建后可回听",r.decide(r.intent("乙","回听")),"允许")
    task=r.intent("甲","导出")
    check("排队时判断",r.decide(task),"允许")
    r.withdraw("乙","导出")
    check("交付前重判旧队列",r.decide(task),"旧素材版本")
    check("新提交也无导出许可",r.decide(r.intent("甲","导出")),"缺少用途许可")
    rev=r.revision;r.withdraw("乙","导出")
    check("重复撤回不制造版本",r.revision,rev)
    check("单用途撤回不影响回听",r.decide(r.intent("甲","回听")),"允许")
    q=r.intent("甲","议程")
    check("其他会议",r.decide(replace(q, room="纸房间乙")),"范围不符")
    check("陌生动作",r.decide(replace(q, action="转换语音")),"角色不符")
    check("无此主体",r.decide(replace(q, subject="纸人丁")),"范围不符")
    print("完成：12 个角色格，11 个时序与范围断言；没有读写真实会议。")
if __name__=="__main__": run()
