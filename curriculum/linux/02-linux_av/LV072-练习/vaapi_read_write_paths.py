"""Abstract surface/image receipts only: no VA API, device or external input."""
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


@dataclass(frozen=True)
class Layout:
    w: int
    h: int
    pitch: tuple
    offset: tuple
    size: int


PADDED=Layout(6,4,(8,10),(4,48),72)
STAGING=Layout(6,4,(10,12),(1,44),70)
SURFACE=Layout(6,4,(12,12),(0,52),80)
PAYLOAD=bytes([10,11,12,13,14,15,20,21,22,23,24,25,30,31,32,33,34,35,40,41,42,43,44,45,
               80,180,81,181,82,182,90,190,91,191,92,192])


def ends(lay):
    need(0<lay.w<=8 and 0<lay.h<=6 and lay.w%2==lay.h%2==0,"shape_not_supported")
    need(all(p>=lay.w for p in lay.pitch) and all(o>=0 for o in lay.offset),"invalid_pitch_or_offset")
    e=tuple(o+(n-1)*p+lay.w for o,p,n in zip(lay.offset,lay.pitch,(lay.h,lay.h//2)))
    need(max(e)<=lay.size<=256,"layout_size_mismatch")
    need(e[0]<=lay.offset[1] or e[1]<=lay.offset[0],"plane_overlap")
    return e


def rows(lay):
    ends(lay)
    return [(o+i*p,o+i*p+lay.w) for o,p,n in zip(lay.offset,lay.pitch,(lay.h,lay.h//2))
            for i in range(n)]


def pack(raw,lay):
    rr=rows(lay)
    need(len(raw)==lay.size,"layout_size_mismatch")
    return b"".join(raw[a:b] for a,b in rr)


def place(values,lay,pad):
    rr=rows(lay)
    need(len(values)==lay.w*len(rr),"visible_size_mismatch")
    data=bytearray([pad])*lay.size
    for i,(a,b) in enumerate(rr):
        data[a:b]=values[i*lay.w:(i+1)*lay.w]
    return bytes(data)


def crop(raw,l,x,y,w,h):
    need(all(v%2==0 for v in (x,y,w,h)),"unaligned_crop")
    need(x>=0 and y>=0 and w>0 and h>0 and x+w<=l.w and y+h<=l.h,"crop_outside_visible")
    vv=pack(raw,l)
    out=[]
    for n,start,ry in ((h,0,y),(h//2,l.w*l.h,y//2)):
        for i in range(ry,ry+n):
            a=start+i*l.w+x
            out.append(vv[a:a+w])
    return b"".join(out)


class Image:
    def __init__(self,layout,raw,scope,kind="staging",revision=None):
        self.layout=layout
        self.raw=raw
        self.scope=scope
        self.kind=kind
        self.revision=revision
        self.mapped=False
        self.destroyed=False
        self.in_use=False

    def map(self):
        need(not self.destroyed,"image_destroyed")
        need(not self.mapped,"already_mapped")
        need(not self.in_use,"image_still_in_use")
        self.mapped=True

    def fill(self,desired):
        need(self.mapped and self.kind=="staging","image_no_write_lease")
        self.raw=place(desired,self.layout,0xD0)

    def read(self):
        need(self.mapped,"no_active_map")
        return pack(self.raw,self.layout)

    def unmap(self):
        need(self.mapped,"no_active_map")
        self.mapped=False

    def destroy(self):
        need(not self.destroyed,"image_destroyed")
        need(not self.mapped,"image_still_mapped")
        need(not self.in_use,"image_still_in_use")
        self.destroyed=True


class Surface:
    def __init__(self,scope=("display-A",7,"surf0")):
        self.scope=scope
        self.revision=0
        self.raw=place(bytes([7])*36,SURFACE,0xE1)
        self.pending=None
        self.lease=None
        self.up=self.down=0

    def idle(self):
        need(self.pending is None,"producer_not_ready")
        need(self.lease is None,"derived_lease_busy")

    def put(self,image):
        self.idle()
        need(image.scope==self.scope and image.kind=="staging","image_scope_mismatch")
        need(not image.destroyed,"image_destroyed")
        need(not image.mapped,"image_still_mapped")
        need(not image.in_use,"image_still_in_use")
        payload=pack(image.raw,image.layout)
        ticket=(*self.scope,self.revision+1)
        image.in_use=True
        self.pending=(ticket,payload,image)
        self.up+=len(payload)
        return ticket

    def submit_gpu(self,expected):
        self.idle()
        ticket=(*self.scope,self.revision+1)
        self.pending=(ticket,expected,None)
        return ticket

    def sync(self,ticket):
        need(self.pending is not None and self.pending[0]==ticket,"ticket_mismatch")
        _,visible,src=self.pending
        self.raw=place(visible,SURFACE,0xE1)
        self.revision=ticket[-1]
        self.pending=None
        if src is not None:
            src.in_use=False

    def derive(self):
        self.idle()
        self.lease=Image(SURFACE,self.raw,self.scope,"derived",self.revision)
        return self.lease

    def release(self,alias):
        need(self.lease is alias and alias is not None,"lease_identity_mismatch")
        alias.destroy()
        self.lease=None

    def get(self):
        self.idle()
        p=pack(self.raw,SURFACE)
        self.down+=len(p)
        return Image(STAGING,place(p,STAGING,0xE3),self.scope,revision=self.revision)


def upload(s, leave_mapped=False):
    u=Image(PADDED,place(bytes(36),PADDED,0xD0),s.scope)
    u.map()
    u.fill(PAYLOAD)
    if not leave_mapped:
        u.unmap()
    return u


def ready_surface():
    s=Surface()
    u=upload(s)
    ticket=s.put(u)
    s.sync(ticket)
    u.destroy()
    return s,ticket


def read_path(mode):
    s,_=ready_surface()
    d=mode=="direct"
    view=s.derive() if d else s.get()
    view.map()
    p=view.read()
    view.unmap()
    s.release(view) if d else view.destroy()
    return {"id":mode,"upload_bytes":s.up,"download_bytes":s.down,"logical_total":s.up+s.down,
            "direct_read_lease":d,"sha256":sha256(p).hexdigest(),
            "completed_revision":s.revision,"released":s.lease is None and view.destroyed}


def gpu_path():
    s,t0=ready_surface()
    first=s.derive()
    first.map()
    prev=first.read()
    first.unmap()
    s.release(first)
    t1=s.submit_gpu(bytes([17])+PAYLOAD[1:])
    pending=s.pending is not None
    s.sync(t1)
    view=s.derive()
    view.map()
    p=view.read()
    view.unmap()
    s.release(view)
    return {"revision":s.revision,"first_y":p[0],"prior_y":prev[0],"pending_before_sync":pending,
            "full_sha_changed":sha256(p).digest()!=sha256(prev).digest(),"old_ticket_matches":t0==t1,
            "destroy_after_unmap":view.destroyed}


def snapshot():
    s,_=ready_surface()
    prior=s.get()
    s.sync(s.submit_gpu(bytes([17])+PAYLOAD[1:]))
    now=s.derive()
    prior.map()
    now.map()
    a,b=prior.read(),now.read()
    out={"staging_revision":prior.revision,"current_revision":now.revision,
         "staging_first_y":a[0],"current_first_y":b[0],
         "remaining_payload_equal":a[1:]==b[1:]}
    prior.unmap()
    now.unmap()
    prior.destroy()
    s.release(now)
    return out


BUDGET={"sync":2,"create":3,"copy":4,"map_verify":1}
CUTOFF=30


def choose(state,allowed,h,held=False):
    if held or state=="busy":
        return ["wait","producer_or_lease_busy"]
    if state=="unknown":
        return ["wait","readiness_unproven"]
    if state=="layout":
        return ["blocked","layout_unverified"]
    if state=="direct":
        return ["direct","no_explicit_read_transfer"]
    need(state=="unsupported","status_unknown")
    if not allowed:
        return ["blocked","copy_policy"]
    if sum(BUDGET.values())>CUTOFF-h:
        return ["blocked","deadline"]
    return ["staged","fallback_eligible"]


def grid():
    m=f=0
    for w,h,pad,gap,sentinel in product((2,4,6,8),(2,4,6),(0,1,2),(0,3,5),(0x10,0xFE)):
        p=w+pad
        l=Layout(w,h,(p,p+1),(gap,gap+h*p+2),gap+h*p+2+(h//2)*(p+1)+4)
        expected=bytes(range(w*(h+h//2)))
        data=place(expected,l,sentinel)
        markers={}
        for off,pitch,n,base in ((l.offset[0],p,h,0),(l.offset[1],p+1,h//2,w*h)):
            for r,c in product(range(n),range(w)):
                markers[off+r*pitch+c]=base+r*w+c
        need(list(data)==[markers.get(i,sentinel) for i in range(l.size)],"layout_point_oracle")
        need(pack(data,l)==expected,"layout_round_trip")
        m+=1
    for s,a,held,h in product(("direct","busy","unknown","layout","unsupported"),(True,False),(True,False),(19,20,21)):
        usable=s=="unsupported" and a and not held and h<=20
        need((choose(s,a,h,held)[0]=="staged")==usable,"fallback_oracle")
        f+=1
    return {"layout_cases":m,"fallback_cases":f}


def swapped():
    y,uv=PAYLOAD[:24],PAYLOAD[24:]
    alt=b"".join(bytes((a,b)) for a,b in zip(uv[1::2],uv[::2]))
    return y+alt


def evidence():
    raw=place(PAYLOAD,PADDED,0xD0)
    alt=swapped()
    return {
        "layout":{"size":PADDED.size,"pitch":PADDED.pitch,"offset":PADDED.offset,"ends":ends(PADDED),
                  "visible_bytes":len(PAYLOAD),"y_sum":sum(PAYLOAD[:24]),"uv_sum":sum(PAYLOAD[24:]),
                  "visible_sha256":sha256(pack(raw,PADDED)).hexdigest(),
                  "crop_hex":crop(raw,PADDED,2,2,4,2).hex(),
                  "whole_storage_diff":raw!=place(PAYLOAD,STAGING,0xE3)},
        "paths":[read_path("direct"),read_path("staged")],"read_after_gpu":gpu_path(),"snapshot":snapshot(),
        "different_uv":{"same_sum":sum(alt)==sum(PAYLOAD),"same_multiset":sorted(alt)==sorted(PAYLOAD),
                        "different_hash":sha256(alt).digest()!=sha256(PAYLOAD).digest(),
                        "first_expected":list(PAYLOAD[24:26]),"first_swapped":list(alt[24:26])},
        "fallback":{"direct":choose("direct",True,20),"allowed":choose("unsupported",True,20),
                    "late":choose("unsupported",True,21),"deny":choose("unsupported",False,20),
                    "busy":choose("busy",True,20),"unknown":choose("unknown",True,20),
                    "forbidden-layout":choose("layout",True,20),"held-alias":choose("unsupported",True,20,True)},
        "budget":{**BUDGET,"total":sum(BUDGET.values()),"deadline":CUTOFF,
                  "available_at20":CUTOFF-20,"available_at21":CUTOFF-21},
        "grids":grid(),
    }


BAD={
    "read-before-finish":(238,"producer_not_ready"),"submit-mapped":(239,"image_still_mapped"),
    "stale-completion":(240,"ticket_mismatch"),"cross-surface":(241,"ticket_mismatch"),
    "map-after-destroy":(242,"image_destroyed"),"destroy-mapped":(243,"image_still_mapped"),
    "put-with-derived":(244,"derived_lease_busy"),"get-with-derived-unmapped":(245,"derived_lease_busy"),
    "overwrite-inflight":(246,"producer_not_ready"),"stride-is-width":(247,"visible_payload_mismatch"),
    "uv-is-swapped":(248,"visible_payload_mismatch"),"odd-crop":(249,"unaligned_crop"),
    "naive-zero-copy":(250,"transfer_claim_mismatch"),"fallback-policy-denied":(251,"fallback_disallowed"),
    "fallback-too-late":(252,"fallback_disallowed"),"fallback-bypasses-wait":(253,"fallback_disallowed"),
    "overlap-planes":(254,"plane_overlap"),"destroy-upload-inflight":(237,"image_still_in_use"),
    "staging-is-live":(236,"snapshot_scope_mismatch"),
}


def reject(name):
    s,t=ready_surface()
    if name=="read-before-finish":
        s.submit_gpu(PAYLOAD)
        s.derive()
    elif name=="submit-mapped":
        s.put(upload(s,True))
    elif name=="stale-completion":
        s.submit_gpu(PAYLOAD)
        s.sync(t)
    elif name=="cross-surface":
        u=Surface(("display-A",7,"surf1"))
        ticket=u.put(upload(u))
        s.submit_gpu(PAYLOAD)
        s.sync(ticket)
    elif name=="map-after-destroy":
        im=s.get()
        im.destroy()
        im.map()
    elif name=="destroy-mapped":
        im=s.derive()
        im.map()
        s.release(im)
    elif name=="put-with-derived":
        s.derive()
        s.put(upload(s))
    elif name=="get-with-derived-unmapped":
        im=s.derive()
        im.map()
        im.unmap()
        s.get()
    elif name=="overwrite-inflight":
        s.submit_gpu(PAYLOAD)
        s.put(upload(s))
    elif name=="stride-is-width":
        wrong=place(PAYLOAD,PADDED,0xD0)[:36]
        need(wrong==PAYLOAD,"visible_payload_mismatch")
    elif name=="uv-is-swapped":
        need(swapped()==PAYLOAD,"visible_payload_mismatch")
    elif name=="odd-crop":
        crop(place(PAYLOAD,PADDED,0xD0),PADDED,1,2,4,2)
    elif name=="naive-zero-copy":
        need(read_path("direct")["logical_total"]==0,"transfer_claim_mismatch")
    elif name.startswith("fallback-"):
        state,allow,h={"fallback-policy-denied":("unsupported",False,20),
                       "fallback-too-late":("unsupported",True,21),
                       "fallback-bypasses-wait":("unknown",True,20)}[name]
        need(choose(state,allow,h)[0]=="staged","fallback_disallowed")
    elif name=="overlap-planes":
        ends(replace(PADDED,offset=(4,20)))
    elif name=="staging-is-live":
        q=snapshot()
        need(q["staging_revision"]==q["current_revision"] and
             q["staging_first_y"]==q["current_first_y"],"snapshot_scope_mismatch")
    else:
        im=upload(s)
        s.put(im)
        im.destroy()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--evidence",action="store_true")
    g.add_argument("--reject",choices=BAD)
    args=p.parse_args()
    try:
        if args.evidence:
            print(json.dumps(evidence(),sort_keys=True,separators=(",",":")))
            return 0
        reject(args.reject)
    except Invalid as exc:
        if args.reject:
            code,reason=BAD[args.reject]
            if str(exc)==reason:
                print(f"{args.reject}: {exc}",file=sys.stderr)
                return code
        print(f"UNVERIFIED: {exc}",file=sys.stderr)
        return 70
    print("UNVERIFIED: bad claim was not rejected",file=sys.stderr)
    return 70


if __name__=="__main__":
    sys.exit(main())
