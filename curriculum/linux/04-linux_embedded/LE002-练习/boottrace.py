"""只处理人工构造的离线事件；单位均为毫秒。"""
from dataclasses import dataclass
from collections import defaultdict

@dataclass(frozen=True)
class Event:
    run: str
    clock: str
    lo: float
    hi: float
    label: str

def elapsed(first, last):
    if (first.run, first.clock) != (last.run, last.clock):
        raise ValueError("不同运行或不同时钟，不得直接相减")
    if first.lo > first.hi or last.lo > last.hi:
        raise ValueError("事件区间颠倒")
    lo, hi = last.lo-first.hi, last.hi-first.lo
    if hi < 0:
        raise ValueError("观测顺序与声明冲突")
    return max(0, lo), hi

def report(events):
    groups = defaultdict(list)
    for ev in events:
        groups[(ev.run,ev.clock)].append(ev)
    for group, rows in groups.items():
        print(" / ".join(group))
        for a,b in zip(rows, rows[1:]):
            print(f"  {a.label} → {b.label}: {elapsed(a,b)} ms（仅表示观测间隔）")

events=[
 Event("A","capture",0,1,"使能边沿"), Event("A","capture",108,110,"首个可解码字节"),
 Event("A","capture",223,228,"出现加载提示"),Event("A","capture",962,967,"出现内核文本"),
 Event("A","kernel",0,0,"内核时间原点"),Event("A","kernel",720,721,"根文件系统消息"),
 Event("B","capture",0,1,"使能边沿"),Event("B","capture",153,155,"首个可解码字节")]
if __name__=="__main__":
    report(events)
