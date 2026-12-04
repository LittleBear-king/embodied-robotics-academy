"""Pure offline reducer. No motor commands, hardware IO, time or network."""
from dataclasses import dataclass
from enum import Enum

class S(str, Enum):
    READY="待命"; APPROACH="接近"; GRIP="取件"; LIFT="举升"; MOVE="转移"; PLACE="放件"; EXIT="撤出"
    DONE="任务完成"; REVIEW="待人工核对"; ABORT="已中止"
FINAL={S.DONE,S.REVIEW,S.ABORT}
EXPECT={
 S.READY:("begin","scheduler",S.APPROACH),S.APPROACH:("at_pick","pose",S.GRIP),
 S.GRIP:("grip_confirmed","gripper",S.LIFT),S.LIFT:("clear_pick","pose",S.MOVE),
 S.MOVE:("at_nest","pose",S.PLACE),S.PLACE:("seated","fixture",S.EXIT),
 S.EXIT:("clear_nest","pose",S.DONE)}
LIMIT={S.APPROACH:80,S.GRIP:40,S.LIFT:50,S.MOVE:100,S.PLACE:60,S.EXIT:50}
@dataclass(frozen=True)
class E:
   seq:int; task:str; epoch:str; ms:int; event:str; source:str
@dataclass(frozen=True)
class Log:
   seq:int; before:S; after:S; outcome:str
class Audit:
    def __init__(self,task="tray7-slot2",epoch="boot-A"):
        self.task,self.epoch=task,epoch
        self.s=S.READY; self.since=0; self.last=-1; self.seen={}; self.records=[]
    def add(self,e):
        before=self.s
        def end(out):
            self.records.append(Log(e.seq,before,self.s,out)); return out
        if e.task!=self.task or e.epoch!=self.epoch: return end("foreign")
        if type(e.seq) is not int or e.seq<0 or type(e.ms) is not int or e.ms<0: return end("invalid")
        if e.seq in self.seen:
            if e==self.seen[e.seq]:return end("duplicate")
            if self.s not in FINAL:self.s=S.REVIEW
            return end("id_conflict")
        self.seen[e.seq]=e
        if self.s in FINAL:return end("terminal")
        if e.ms<self.last:
            self.s=S.REVIEW;return end("clock_order")
        self.last=e.ms
        if self.s in LIMIT and e.ms-self.since>LIMIT[self.s]:
            self.s=S.REVIEW;return end("expired")
        if e.event=="cancel" and e.source=="operator":
            self.s=S.ABORT if before in {S.READY,S.APPROACH} else S.REVIEW
            return end("cancel")
        if e.event=="tick" and e.source=="clock":return end("tick")
        want,src,nxt=EXPECT[self.s]
        if (e.event,e.source)!=(want,src):return end("no_guard")
        self.s=nxt;self.since=e.ms;return end("advance")

def nominal():
    facts=[(0,"begin","scheduler"),(30,"at_pick","pose"),(55,"grip_confirmed","gripper"),
        (85,"clear_pick","pose"),(150,"at_nest","pose"),(180,"seated","fixture"),(210,"clear_nest","pose")]
    return [E(i,"tray7-slot2","boot-A",t,k,s) for i,(t,k,s) in enumerate(facts,1)]
if __name__=="__main__":
    for name,events in [("完整",nominal()),("缺夹持",nominal()[:2]+[E(8,"tray7-slot2","boot-A",71,"tick","clock")])]:
        a=Audit()
        for e in events:a.add(e)
        print(name,[(z.seq,z.outcome,z.after.value) for z in a.records])
