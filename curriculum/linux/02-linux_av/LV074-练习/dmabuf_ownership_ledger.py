"""DMA-BUF teaching ledger using symbols; no actual file descriptors or interfaces."""
import argparse
from dataclasses import dataclass, replace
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


LAYOUT=("NV12","linear","6x4","two-declared-planes")
BUDGET={"read":4,"copy":6,"verify":3}


@dataclass(frozen=True)
class Fence:
    obj:tuple
    revision:int


@dataclass
class Content:
    value:int=0
    revision:int=0
    pending:Fence | None=None


@dataclass
class Import:
    obj:tuple
    attached:bool=False
    mapped:bool=False
    reading:bool=False


@dataclass
class View:
    obj:tuple
    active:bool=False


def access_reason(has_ref,mapped,waiting,matching,permitted):
    checks=((has_ref,"no_import_reference"),(mapped,"device_not_mapped"),
            (not waiting,"producer_pending"),(matching,"fence_scope_mismatch"),
            (permitted,"access_conflict"))
    return next((msg for ok,msg in checks if not ok),None)


class Lab:
    def __init__(self):
        self.objects={}
        self.known=set()
        self.handles={}
        self.imports={}
        self.views={}

    def refs(self,k):
        return [sum(x==k for x in self.handles.values()),sum(i.obj==k for i in self.imports.values()),
                sum(v.obj==k for v in self.views.values()),
                int(k in self.objects and self.objects[k].pending is not None)]

    def live(self,k):
        return k in self.objects

    def collect(self,k):
        if not any(self.refs(k)):
            self.objects.pop(k,None)

    def create(self,k,h):
        need(k not in self.known and h not in self.handles,"identity_already_used")
        self.known.add(k)
        self.objects[k]=Content()
        self.handles[h]=k
        return k

    def lookup(self,h):
        need(h in self.handles,"handle_not_live")
        return self.handles[h]

    def share(self,h,dest):
        k=self.lookup(h)
        need(dest not in self.handles,"handle_already_issued")
        self.handles[dest]=k

    def close(self,h):
        k=self.lookup(h)
        del self.handles[h]
        self.collect(k)

    def access_is_clear(self,k):
        return not any(i.obj==k and i.reading for i in self.imports.values()) and not any(
            v.obj==k and v.active for v in self.views.values())

    def submit_write(self,h):
        k=self.lookup(h)
        b=self.objects[k]
        need(b.pending is None and self.access_is_clear(k),"access_conflict")
        ticket=Fence(k,b.revision+1)
        b.pending=ticket
        return ticket

    def finish_write(self,t,value):
        b=self.objects.get(t.obj)
        need(b is not None and b.pending==t,"fence_scope_mismatch")
        b.value,b.revision,b.pending=value,t.revision,None
        self.collect(t.obj)
        return t

    def check_ready(self,k,proof):
        b=self.objects[k]
        need(b.pending is None,"producer_pending")
        need(b.revision>0 and proof==Fence(k,b.revision),"fence_scope_mismatch")

    def get_import(self,name,h,layout=LAYOUT):
        k=self.lookup(h)
        need(layout==LAYOUT,"layout_contract_mismatch")
        need(name not in self.imports,"import_already_exists")
        self.imports[name]=Import(k)

    def attach(self,name):
        i=self.imports[name]
        need(not i.attached,"attachment_exists")
        i.attached=True

    def map_device(self,name):
        i=self.imports[name]
        need(i.attached and not i.mapped,"attachment_unavailable")
        i.mapped=True

    def device_start(self,name,proof):
        i=self.imports.get(name)
        b=self.objects[i.obj] if i else None
        reason=access_reason(i is not None,bool(i and i.mapped),bool(b and b.pending),
                             bool(b and b.revision>0 and proof==Fence(i.obj,b.revision)),
                             bool(i and self.access_is_clear(i.obj)))
        need(reason is None,reason)
        i.reading=True
        return b.value

    def device_end(self,name):
        i=self.imports[name]
        need(i.reading,"device_access_inactive")
        i.reading=False

    def unmap_device(self,name):
        i=self.imports[name]
        need(not i.reading,"device_access_active")
        need(i.mapped,"device_not_mapped")
        i.mapped=False

    def detach(self,name):
        i=self.imports[name]
        need(not i.mapped,"attachment_still_mapped")
        need(i.attached,"attachment_unavailable")
        i.attached=False

    def put_import(self,name):
        i=self.imports[name]
        need(not i.attached,"import_still_attached")
        del self.imports[name]
        self.collect(i.obj)

    def map_cpu(self,name,h):
        k=self.lookup(h)
        need(name not in self.views,"cpu_view_exists")
        self.views[name]=View(k)

    def cpu_begin(self,name,h,proof):
        v=self.views[name]
        need(self.lookup(h)==v.obj,"handle_scope_mismatch")
        self.check_ready(v.obj,proof)
        need(self.access_is_clear(v.obj),"access_conflict")
        v.active=True

    def cpu_read(self,name):
        v=self.views[name]
        need(v.active,"cpu_access_inactive")
        return self.objects[v.obj].value

    def cpu_end(self,name,h):
        v=self.views[name]
        need(self.lookup(h)==v.obj,"handle_scope_mismatch")
        need(v.active,"cpu_access_inactive")
        v.active=False

    def unmap_cpu(self,name):
        v=self.views[name]
        need(not v.active,"cpu_access_active")
        del self.views[name]
        self.collect(v.obj)


OLD=("B",7)
NEW=("B",8)
SOURCE=("producer",5)
PEER=("peer",5)


def setup(shared=True):
    lab=Lab()
    lab.create(OLD,SOURCE)
    pending=lab.submit_write(SOURCE)
    if shared:
        lab.share(SOURCE,PEER)
        lab.get_import("codec",PEER)
    return lab,pending


def handoff():
    m=Lab()
    log=[]
    device=[]
    def cut(label):
        log.append([label,m.refs(OLD),m.live(OLD)])
        i=m.imports.get("codec")
        if i is not None:
            device.append([label,i.attached,i.mapped,i.reading])
    m.create(OLD,SOURCE)
    cut("export")
    t=m.submit_write(SOURCE)
    cut("write-pending")
    m.share(SOURCE,PEER)
    cut("delivered")
    m.get_import("codec",PEER)
    cut("got-reference")
    m.close(SOURCE)
    m.close(PEER)
    cut("after-last-user-close")
    m.create(NEW,SOURCE)
    value_new=m.objects[m.lookup(SOURCE)].value
    m.finish_write(t,42)
    cut("write-finished")
    m.attach("codec")
    cut("attached")
    m.map_device("codec")
    cut("mapped")
    value=m.device_start("codec",t)
    cut("reader-started")
    m.device_end("codec")
    cut("reader-released")
    m.unmap_device("codec")
    cut("unmapped")
    m.detach("codec")
    cut("detached")
    m.put_import("codec")
    cut("import-put")
    return {"old":OLD,"new":NEW,"producer_slot":[SOURCE[1],SOURCE[1]],"reader_value":value,
            "new_value":value_new,"ledger":log,"device_lifecycle":device,"ledger_sha256":sha256(canon(log).encode("ascii")).hexdigest(),
            "object_retired":not m.live(OLD),"successor_survives":m.live(NEW)}


def cpu_story():
    m,t=setup(False)
    m.finish_write(t,23)
    replacement=("producer",9)
    m.share(SOURCE,replacement)
    m.map_cpu("view",SOURCE)
    m.close(SOURCE)
    samescope=m.lookup(replacement)==m.views["view"].obj
    try:
        m.cpu_read("view")
    except Invalid as e:
        need(str(e)=="cpu_access_inactive","cpu_oracle")
        no_read=True
    else:
        no_read=False
    m.cpu_begin("view",replacement,t)
    value=m.cpu_read("view")
    m.cpu_end("view",replacement)
    m.close(replacement)
    before=m.refs(OLD)
    alive=m.live(OLD)
    m.unmap_cpu("view")
    return {"active_value":value,"same_object_handle":samescope,"bracket_required_after_ready":no_read,
            "after_close_with_view":before,"alive_with_view":alive,"retired_after_unmap":not m.live(OLD)}


def queue_receipt():
    # The returned integer is a bit of printed metadata, not an inserted key.
    m,t=setup()
    m.finish_write(t,42)
    m.close(SOURCE)
    m.close(PEER)
    before=len(m.handles)
    number=PEER[1]
    return {"returned_number":number,"table_live_before":before,"table_live_after":len(m.handles),
            "stable_import_remains":"codec" in m.imports}


def reject_import_unchanged():
    m,_=setup(False)
    expected=m.refs(OLD)
    try:
        m.get_import("codec",SOURCE,("NV21",*LAYOUT[1:]))
    except Invalid as e:
        return str(e)=="layout_contract_mismatch" and m.refs(OLD)==expected
    return False


def choose(share_supported,ready,layout,permit,isolated,h):
    if not ready or not isolated:
        return ["wait","work_pending"]
    if not layout:
        return ["blocked","layout_or_semantics"]
    if share_supported:
        return ["share","compatible"]
    if not permit:
        return ["blocked","policy"]
    if sum(BUDGET.values())>30-h:
        return ["blocked","deadline"]
    return ["copy","fallback_eligible"]


def fallbacks():
    good=(False,True,True,True,True,17)
    return {"known_supported":choose(True,*good[1:]),"incompatible_safe":choose(*good),
            "deadline":choose(*good[:5],18),"not_allowed":choose(False,True,True,False,True,17),
            "source_unready":choose(False,False,True,True,True,17),
            "scope_missing":choose(False,True,False,True,True,17),
            "held":choose(False,True,True,True,False,17)}


def grid():
    a=b=c=0
    for handle,imp,view,work in product((False,True),repeat=4):
        m,t=setup(False)
        if imp:
            m.get_import("codec",SOURCE)
        if view:
            m.map_cpu("cpu",SOURCE)
        if not work:
            m.finish_write(t,5)
        if not handle:
            m.close(SOURCE)
        names=[k for truth,k in zip((handle,imp,view,work),("fd","driver","view","work")) if truth]
        need(m.live(OLD)==bool(names) and sum(m.refs(OLD))==len(names),"ref_oracle")
        a+=1
    for h,m,p,s,x in product((False,True),repeat=5):
        permit=set(("reference","mapping","ready","bound","grant"))
        policy={word for flag,word in zip((h,m,not p,s,x), sorted(permit)) if flag}
        need((access_reason(h,m,p,s,x) is None)==(policy==permit),"access_oracle")
        b+=1
    for a0,b0,c0,d0,e0,h in product(*([(False,True)]*5), (16,17,18)):
        approved=not a0 and b0 and c0 and d0 and e0 and h<=17
        need((choose(a0,b0,c0,d0,e0,h)[0]=="copy")==approved,"fallback_oracle")
        c+=1
    return {"reference_masks":a,"access_masks":b,"fallback_combinations":c}


def evidence():
    return {"handoff":handoff(),"cpu":cpu_story(),"queue_receipt":queue_receipt(),
            "reject_import_unchanged":reject_import_unchanged(),"fallback":fallbacks(),"grids":grid(),
            "budget":{**BUDGET,"total":sum(BUDGET.values()),"deadline":30,"remaining17":13,"remaining18":12}}


REJECT={
    "close-after-use":(235,"handle_not_live"),"fd-is-object":(236,"object_identity_mismatch"),
    "get-is-ready":(237,"producer_pending"),"attach-is-map":(238,"device_not_mapped"),
    "wrong-fence-object":(239,"fence_scope_mismatch"),"old-generation-fence":(240,"fence_scope_mismatch"),
    "old-revision-fence":(241,"fence_scope_mismatch"),"cpu-sync-is-fence":(242,"producer_pending"),
    "no-cpu-bracket":(243,"cpu_access_inactive"),"sync-wrong-handle":(244,"handle_scope_mismatch"),
    "detach-mapped":(245,"attachment_still_mapped"),"unmap-reader":(246,"device_access_active"),
    "put-attached":(247,"import_still_attached"),"closed-table-means-freed":(248,"lifetime_claim_mismatch"),
    "dq-number-is-new-fd":(249,"handle_claim_mismatch"),"bad-layout":(250,"layout_contract_mismatch"),
    "copy-disallowed":(251,"fallback_disallowed"),"copy-too-late":(252,"fallback_disallowed"),
    "copy-bypasses-busy":(253,"fallback_disallowed"),"unmap-active-cpu":(254,"cpu_access_active"),
}


def reject(name):
    m,t=setup()
    if name=="close-after-use":
        m.close(SOURCE)
        m.lookup(SOURCE)
    elif name=="fd-is-object":
        m.close(SOURCE)
        m.create(NEW,SOURCE)
        need(m.lookup(SOURCE)==OLD,"object_identity_mismatch")
    elif name=="get-is-ready":
        m.attach("codec")
        m.map_device("codec")
        m.device_start("codec",t)
    elif name=="cpu-sync-is-fence":
        m.map_cpu("v",SOURCE)
        m.cpu_begin("v",SOURCE,t)
    elif name=="closed-table-means-freed":
        i=handoff()["ledger"][4]
        need(not i[2],"lifetime_claim_mismatch")
    elif name=="dq-number-is-new-fd":
        i=queue_receipt()
        need(i["table_live_after"]>i["table_live_before"],"handle_claim_mismatch")
    elif name=="bad-layout":
        m.get_import("other",SOURCE,("NV21",*LAYOUT[1:]))
    elif name.startswith("copy-"):
        case={"copy-disallowed":"not_allowed","copy-too-late":"deadline","copy-bypasses-busy":"held"}[name]
        need(fallbacks()[case][0]=="copy","fallback_disallowed")
    else:
        m.finish_write(t,42)
        if name in ("no-cpu-bracket","sync-wrong-handle","unmap-active-cpu"):
            m.map_cpu("v",SOURCE)
            if name=="no-cpu-bracket":
                m.cpu_read("v")
            elif name=="sync-wrong-handle":
                h=("producer",99)
                m.create(NEW,h)
                m.cpu_begin("v",h,t)
            else:
                m.cpu_begin("v",SOURCE,t)
                m.unmap_cpu("v")
            return
        m.attach("codec")
        if name=="attach-is-map":
            m.device_start("codec",t)
            return
        m.map_device("codec")
        if name=="wrong-fence-object":
            m.device_start("codec",replace(t,obj=("K",7)))
        elif name=="old-generation-fence":
            m.device_start("codec",replace(t,obj=("B",6)))
        elif name=="old-revision-fence":
            m.finish_write(m.submit_write(SOURCE),43)
            m.device_start("codec",t)
        elif name=="detach-mapped":
            m.detach("codec")
        elif name=="unmap-reader":
            m.device_start("codec",t)
            m.unmap_device("codec")
        else:
            m.put_import("codec")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--evidence",action="store_true")
    g.add_argument("--reject",choices=REJECT)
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
