"""Abstract bounded queue ledger. No V4L2 calls, devices, time, media or sockets."""
import argparse
from collections import Counter
from dataclasses import asdict, dataclass, replace
from hashlib import sha256
from itertools import product
import json
import sys


class Invalid(ValueError):
    pass


def need(ok, reason):
    if not ok:
        raise Invalid(reason)


def canon(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"))


def counts(states):
    c=Counter(states)
    return {x:c[x] for x in ("user","queued","done","held")}


@dataclass(frozen=True)
class Plane:
    length:int
    used:int
    offset:int

    def payload(self):
        need(0<=self.offset<=self.used<=self.length,"plane_extent_invalid")
        return self.used-self.offset


@dataclass(frozen=True)
class Ticket:
    generation:int
    lane:str
    slot:int
    loan:int


@dataclass
class Slot:
    state:str="user"
    ticket:Ticket | None=None
    source:str | None=None
    completion:tuple | None=None


class Ledger:
    def __init__(self,generation=7):
        self.gen=generation
        self.serial=0
        self.slots={k:[Slot(),Slot()] for k in ("OUTPUT","CAPTURE")}
        self.ready={k:[] for k in self.slots}
        self.streaming=set()
        self.draining=False
        self.last_emitted=False
        self.last_seen=False
        self.aborted=False
        self.drain_members=()
        self.submitted=[]
        self.returned=[]
        self.media=[]
        self.capture_classes=[]
        self.capture_errors=[]
        self.bad_bytes=0
        self.trace=[]

    def record(self,event,t=None,**info):
        self.trace.append({"i":len(self.trace),"event":event,"ticket":None if t is None else asdict(t),**info})

    def q(self,lane,index,source=None):
        need(not self.aborted and not self.last_seen,"new_input_closed")
        if lane=="OUTPUT":
            need(not self.draining,"new_input_closed")
            need(source is not None and source not in self.submitted,"source_identity_mismatch")
        else:
            need(lane=="CAPTURE" and source is None,"queue_direction_mismatch")
        need(0<=index<2,"slot_scope_mismatch")
        slot=self.slots[lane][index]
        need(slot.state=="user","slot_not_user_owned")
        self.serial+=1
        t=Ticket(self.gen,lane,index,self.serial)
        slot.state,slot.ticket,slot.source,slot.completion="queued",t,source,None
        if lane=="OUTPUT":
            self.submitted.append(source)
        self.record("QBUF",t,source=source)
        return t

    def start(self,lane):
        need(not self.aborted and lane in self.slots,"stream_scope_mismatch")
        self.streaming.add(lane)
        self.record("STREAMON",lane=lane)

    def matched(self,t,lane):
        need(t.generation==self.gen and t.lane==lane and 0<=t.slot<2,"ticket_scope_mismatch")
        s=self.slots[lane][t.slot]
        need(s.ticket==t,"ticket_scope_mismatch")
        return s

    def move_done(self,t,completion,lane):
        need(len(self.streaming)==2 and not self.aborted,"both_streams_required")
        slot=self.matched(t,lane)
        need(slot.state=="queued","slot_not_queued")
        slot.state,slot.completion="done",completion
        self.ready[lane].append(t)
        self.record("DONE",t,detail=completion)

    def finish_input(self,t):
        self.move_done(t,None,"OUTPUT")

    def finish_capture(self,t,source,part,plane,error=False,last=False):
        n=plane.payload()
        need(not self.last_emitted,"capture_terminal_already")
        need(not last or self.draining,"last_outside_drain")
        need((source in self.submitted if n or error else last and source is None),
             "source_identity_mismatch")
        self.move_done(t,(source,part,n,error,last),"CAPTURE")
        self.last_emitted=self.last_emitted or last

    def dq(self,lane):
        if not self.ready[lane]:
            return "EPIPE" if lane=="CAPTURE" and self.last_seen else "EAGAIN"
        t=self.ready[lane].pop(0)
        slot=self.matched(t,lane)
        need(slot.state=="done","not_done")
        if lane=="OUTPUT":
            self.returned.append(slot.source)
            self.record("DQBUF-input",t,source=slot.source)
            item=slot.source
        else:
            src,part,size,err,last=slot.completion
            self.last_seen=self.last_seen or last
            kind="error" if err else "media" if size else "terminal-only"
            self.capture_classes.append(kind)
            if err:
                self.capture_errors.append(src)
                self.bad_bytes+=size
            if kind=="media":
                self.media.append([src,part,size])
                slot.state="held"
            self.record("DQBUF-capture",t,source=src,part=part,size=size,kind=kind,last=last)
            item={"kind":kind,"source":src,"bytes":size,"last":last,"ticket":t}
        if slot.state!="held":
            slot.state,slot.ticket,slot.source,slot.completion="user",None,None,None
        return item

    def release(self,t):
        s=self.matched(t,"CAPTURE")
        need(s.state=="held","consumer_not_holding")
        s.state,s.ticket,s.source,s.completion="user",None,None,None
        self.record("RELEASE",t)

    def drain(self):
        need(len(self.streaming)==2 and not self.aborted,"both_streams_required")
        need(not self.draining,"already_draining")
        self.draining=True
        self.drain_members=tuple(self.submitted)
        self.record("STOP-ADMISSION",inputs=self.drain_members)

    def pending_inputs(self):
        return [x for x in self.drain_members if x not in self.returned]

    def drain_complete(self):
        return self.draining and not self.aborted and self.last_seen and not self.pending_inputs()

    def inventory(self):
        return {k:counts(s.state for s in slots) for k,slots in self.slots.items()}

    def off(self,lane):
        self.streaming.discard(lane)
        self.aborted=True
        self.ready[lane].clear()
        r=d=0
        for s in self.slots[lane]:
            if s.state in ("queued","done"):
                d+=int(s.state=="done")
                r+=1
                self.record("RECLAIM-not-delivery",s.ticket,was=s.state)
                s.state,s.ticket,s.source,s.completion="user",None,None,None
        self.record("STREAMOFF",lane=lane,reclaimed=r,previously_done=d)
        return r,d


def opened():
    m=Ledger()
    m.start("CAPTURE")
    m.start("OUTPUT")
    return m


def normal():
    m=Ledger()
    p0=m.q("CAPTURE",0)
    p1=m.q("CAPTURE",1)
    a=m.q("OUTPUT",0,"A")
    b=m.q("OUTPUT",1,"B")
    m.start("CAPTURE")
    m.start("OUTPUT")
    m.finish_input(a)
    m.dq("OUTPUT")
    c=m.q("OUTPUT",0,"C")
    m.finish_capture(p0,"B",0,Plane(16,7,2))
    m.dq("CAPTURE")
    m.finish_capture(p1,"B",1,Plane(16,8,2))
    m.dq("CAPTURE")
    s=m.inventory()["CAPTURE"]
    starved={"queued_targets":s["queued"],"consumer_holds":s["held"],"status":m.dq("CAPTURE")}
    m.release(p0)
    p2=m.q("CAPTURE",0)
    recovered=m.inventory()["CAPTURE"]["queued"]
    m.drain()
    m.finish_capture(p2,"A",0,Plane(16,7,3))
    m.dq("CAPTURE")
    m.release(p2)
    m.release(p1)
    p3=m.q("CAPTURE",1)
    m.finish_capture(p3,"C",0,Plane(16,9,2),error=True)
    m.dq("CAPTURE")
    p4=m.q("CAPTURE",1)
    m.finish_capture(p4,None,None,Plane(16,0,0),last=True)
    m.dq("CAPTURE")
    cut={"last_seen":m.last_seen,"drain_complete":m.drain_complete(),
         "pending_inputs":m.pending_inputs(),"next_capture":m.dq("CAPTURE")}
    for x in (b,c):
        m.finish_input(x)
        m.dq("OUTPUT")
    return {"submitted":m.submitted,"output_returns":m.returned,"published":m.media,
            "published_bytes":sum(r[2] for r in m.media),"capture_classes":m.capture_classes,
            "capture_errors":m.capture_errors,"bad_bytes_not_published":m.bad_bytes,
            "first_output_return":m.returned[0],"first_media_source":m.media[0][0],
            "reused_output_slot":[a.slot,c.slot],"different_output_loans":a.loan!=c.loan,
            "starved":starved,"targets_after_one_release":recovered,"after_last":cut,
            "drain_complete":m.drain_complete(),"media_accepted":not m.capture_errors and
            set(m.submitted)=={r[0] for r in m.media},"counts":m.inventory(),
            "trace":m.trace,"trace_sha256":sha256(canon(m.trace).encode("ascii")).hexdigest()}


def last_media():
    m=opened()
    t=m.q("OUTPUT",0,"A")
    v=m.q("CAPTURE",0)
    m.drain()
    m.finish_capture(v,"A",0,Plane(16,7,1),last=True)
    m.dq("CAPTURE")
    m.release(v)
    m.finish_input(t)
    m.dq("OUTPUT")
    return {"end":m.last_seen,"media":m.media[0],"complete":m.drain_complete()}


def abort():
    m=opened()
    m.q("OUTPUT",0,"A")
    p=m.q("CAPTURE",0)
    m.q("CAPTURE",1)
    m.finish_capture(p,"A",0,Plane(16,7,2))
    c,l=m.off("CAPTURE")
    o,_=m.off("OUTPUT")
    return {"reclaimed_output":o,"reclaimed_capture":c,"completed_unseen_capture_lost":l,
            "published":len(m.media),"drain_complete":m.drain_complete(),"stopped":not m.streaming}


def switch(m,h,allowed=True,same=True,newgen=8):
    if m.streaming or not m.aborted:
        return ["blocked","streams_not_reclaimed"]
    if m.inventory()["CAPTURE"]["held"]:
        return ["blocked","consumer_lease"]
    if not allowed:
        return ["blocked","policy"]
    if not same:
        return ["blocked","semantics"]
    if newgen<=m.gen:
        return ["blocked","generation"]
    if 6+17+7>60-h:
        return ["blocked","deadline"]
    return ["eligible","same_contract"]


def behind_consumer():
    m=opened()
    m.q("OUTPUT",0,"A")
    p=m.q("CAPTURE",0)
    m.finish_capture(p,"A",0,Plane(16,7,2))
    m.dq("CAPTURE")
    m.off("CAPTURE")
    m.off("OUTPUT")
    return m,p


def fallbacks():
    m,p=behind_consumer()
    before=switch(m,30)
    m.release(p)
    return {"held_before_release":before,"released_at30":switch(m,30),"late_at31":switch(m,31),
            "different_contract":switch(m,30,same=False),"generation_reused":switch(m,30,newgen=7),
            "unapproved":switch(m,30,allowed=False)}


def grids():
    a,b=0,0
    for l,u,o in product(range(9),repeat=3):
        # Build an allocation mask and every permitted prefix independently.
        allowed=[(len(before),len(before)+len(span),len(span))
                 for i in range(l+1) for j in range(i,l+1)
                 for before,span in [(range(i),range(i,j))]]
        want=next((s for io,iu,s in allowed if io==o and iu==u),None)
        try:
            got=Plane(l,u,o).payload()
        except Invalid:
            got=None
        need(got==want,"plane_oracle")
        b+=1
    o=("user","queued","done")
    c=(*o,"held")
    for ls,rs in product(product(o,repeat=2),product(c,repeat=2)):
        for tt in (ls,rs):
            q=counts(tt)
            partition={x:{i for i,v in enumerate(tt) if v==x} for x in c}
            need(all(q[x]==len(partition[x]) for x in c) and
                 set().union(*partition.values())=={0,1},"ownership_oracle")
        a+=1
    return {"ownership_ledgers":a,"plane_extents":b}


def evidence():
    return {"normal":normal(),"nonempty_last":last_media(),"abort":abort(),"fallback":fallbacks(),
            "planes":{"length":16,"bytesused":7,"offset":2,"payload":Plane(16,7,2).payload()},
            "grids":grids(),"budget":{"cleanup":6,"software_init":17,"first_output":7,"deadline":60}}


REJECT={
    "one-stream":(234,"both_streams_required"),"double-q":(235,"slot_not_user_owned"),
    "wrong-lane":(236,"ticket_scope_mismatch"),"old-generation":(237,"ticket_scope_mismatch"),
    "old-loan":(238,"ticket_scope_mismatch"),"requeue-held":(239,"slot_not_user_owned"),
    "no-capture-credit":(240,"slot_not_queued"),"after-drain-submit":(241,"new_input_closed"),
    "empty-last-is-media":(242,"capture_class_mismatch"),"nonempty-last-ignored":(243,"capture_class_mismatch"),
    "error-is-media":(244,"capture_class_mismatch"),"eagain-is-eof":(245,"completion_scope_mismatch"),
    "last-alone":(246,"drain_incomplete"),"fifo-join":(247,"source_identity_mismatch"),
    "bytesused-is-payload":(248,"payload_extent_mismatch"),"invalid-plane":(249,"plane_extent_invalid"),
    "abort-as-output":(250,"output_claim_mismatch"),"fallback-held":(251,"fallback_disallowed"),
    "fallback-late":(252,"fallback_disallowed"),"fallback-changed":(253,"fallback_disallowed"),
    "switch-while-streaming":(254,"fallback_disallowed"),
}


def reject(name):
    if name=="one-stream":
        m=Ledger()
        t=m.q("OUTPUT",0,"A")
        m.start("OUTPUT")
        m.finish_input(t)
    elif name in ("double-q","wrong-lane","old-generation","old-loan","after-drain-submit"):
        m=opened()
        t=m.q("OUTPUT",0,"A")
        if name=="double-q":
            m.q("OUTPUT",0,"B")
        elif name=="wrong-lane":
            m.finish_input(m.q("CAPTURE",0))
        elif name=="old-generation":
            m.finish_input(replace(t,generation=6))
        elif name=="old-loan":
            m.finish_input(t)
            m.dq("OUTPUT")
            m.q("OUTPUT",0,"B")
            m.finish_input(t)
        else:
            m.drain()
            m.q("OUTPUT",1,"B")
    elif name in ("requeue-held","no-capture-credit"):
        m=opened()
        m.q("OUTPUT",0,"A")
        t=m.q("CAPTURE",0)
        m.finish_capture(t,"A",0,Plane(16,7,2))
        m.dq("CAPTURE")
        if name=="requeue-held":
            m.q("CAPTURE",0)
        else:
            m.finish_capture(t,"A",1,Plane(16,7,2))
    elif name=="nonempty-last-ignored":
        need(not last_media()["media"],"capture_class_mismatch")
    elif name in ("empty-last-is-media","error-is-media","eagain-is-eof","last-alone","fifo-join"):
        q=normal()
        if name=="empty-last-is-media":
            need(q["capture_classes"][-1]=="media","capture_class_mismatch")
        elif name=="error-is-media":
            need(any(r[0]=="C" for r in q["published"]),"capture_class_mismatch")
        elif name=="eagain-is-eof":
            need(q["starved"]["status"]==q["after_last"]["next_capture"],"completion_scope_mismatch")
        elif name=="last-alone":
            need(q["after_last"]["drain_complete"],"drain_incomplete")
        else:
            need(q["first_output_return"]==q["first_media_source"],"source_identity_mismatch")
    elif name=="bytesused-is-payload":
        need(Plane(16,7,2).payload()==7,"payload_extent_mismatch")
    elif name=="invalid-plane":
        Plane(16,6,7).payload()
    elif name=="abort-as-output":
        need(abort()["published"]==1,"output_claim_mismatch")
    elif name=="switch-while-streaming":
        need(switch(opened(),30)[0]=="eligible","fallback_disallowed")
    else:
        k={"fallback-held":"held_before_release","fallback-late":"late_at31",
           "fallback-changed":"different_contract"}[name]
        need(fallbacks()[k][0]=="eligible","fallback_disallowed")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument("--evidence",action="store_true")
    group.add_argument("--reject",choices=REJECT)
    ns=p.parse_args()
    try:
        if ns.evidence:
            print(canon(evidence()))
            return 0
        reject(ns.reject)
    except Invalid as e:
        if ns.reject:
            code,r=REJECT[ns.reject]
            if str(e)==r:
                print(f"{ns.reject}: {e}",file=sys.stderr)
                return code
        print(f"UNVERIFIED: {e}",file=sys.stderr)
        return 70
    print("UNVERIFIED: bad claim was not rejected",file=sys.stderr)
    return 70


if __name__=="__main__":
    sys.exit(main())
