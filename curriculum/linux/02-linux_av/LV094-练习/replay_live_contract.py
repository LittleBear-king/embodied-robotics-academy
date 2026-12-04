"""LV094 synthetic replay and live proof: no timers, files, media, or service."""
import dataclasses as dc
import hashlib
import itertools
import json
import sys

ARCHIVE_SCOPE, LIVE_SCOPE = "study-asset", "study-live"
OBS_CLOCK = "virtual-arrival"
NEGATIVES = """wrong_mode wrong_archive_scope wrong_archive_gen wrong_archive_digest
bad_index missing_anchor bad_dependency wrong_clip overlap_pts duplicate_frame wrong_target
wrong_live_scope old_live_epoch wrong_live_clock bad_live_sequence arrival_order gap_payload
bad_end live_receipt_after_end forged_cursor unknown_cursor_ref bad_retention negative_slot
wrong_storage_status wrong_epoch_request""".split()


@dc.dataclass(frozen=True)
class Frame:
    n: int
    pts: int
    length: int
    dependency: int | None
    pixels: str


@dc.dataclass(frozen=True)
class Archive:
    ident: str
    scope: str
    generation: int
    clock: str
    bounds: tuple
    rows: tuple
    index: tuple
    digest: str
    proof: str


@dc.dataclass(frozen=True)
class LiveRecord:
    scope: str
    epoch: int
    clock: str
    n: int
    arrival: int
    kind: str
    data: Frame | None


@dc.dataclass(frozen=True)
class Cursor:
    epoch: int
    next: int
    last: int | None = None


def need(ok,why):
    if not ok:
        raise ValueError(why)


def rows_of(records):
    return [dc.asdict(r) for r in records]


def fingerprint(records):
    return hashlib.sha256(json.dumps(rows_of(records),sort_keys=True,separators=(",",":")).encode()).hexdigest()


def frames(tag,n=6):
    return tuple(Frame(i,10*i,10,None if i%3==0 else i-1,tag+str(i)) for i in range(n))


def asset(ident,gen,tag,proof="CERTIFIED",size=6):
    rows=frames(tag,size)
    return Archive(ident,ARCHIVE_SCOPE,gen,"asset:"+ident,(0,10*size),rows,
                   tuple((f.pts,f.n) for f in rows),fingerprint(rows),proof)


def open_archive(mode, archive, generation):
    need(mode in ("replay","live"),"wrong_mode")
    if mode=="live":
        return "UNSUPPORTED_IN_LIVE"
    need(archive.scope==ARCHIVE_SCOPE and archive.clock=="asset:"+archive.ident,"wrong_archive_scope")
    need(archive.generation==generation,"wrong_archive_gen")
    need(archive.proof in ("CERTIFIED","VISIBLE_ONLY"),"wrong_storage_status")
    if archive.proof!="CERTIFIED":
        return "ARCHIVE_UNPROVEN"
    ids=[f.n for f in archive.rows]
    need(len(ids)==len(set(ids)),"duplicate_frame")
    need(ids==list(range(len(ids))) and ids,"bad_index")
    begin,end=archive.bounds
    first=archive.rows[0]
    last=archive.rows[-1]
    need(first.pts==begin and last.pts+last.length==end and begin<end,"wrong_clip")
    need(first.dependency is None,"missing_anchor")
    for i,f in enumerate(archive.rows):
        need(type(f.pts) is int and type(f.length) is int and f.length>0 and
             begin<=f.pts and f.pts+f.length<=end,"wrong_clip")
        if i:
            prior=archive.rows[i-1]
            need(f.pts>=prior.pts+prior.length,"overlap_pts")
            need(f.dependency is None or f.dependency==i-1,"bad_dependency")
    need(archive.index==tuple((f.pts,f.n) for f in archive.rows),"bad_index")
    need(archive.digest==fingerprint(archive.rows),"wrong_archive_digest")
    return archive


def seek(mode,opened,target):
    need(mode in ("replay","live"),"wrong_mode")
    if mode=="live":
        return "UNSUPPORTED_IN_LIVE"
    need(type(target) is int,"wrong_target")
    lo,hi=opened.bounds
    if target<lo or target>hi:
        return "OUTSIDE"
    first=next((f for f in opened.rows if f.pts>=target),None)
    if first is None:
        return "END"
    path=[first.n]
    while opened.rows[path[-1]].dependency is not None:
        path.append(opened.rows[path[-1]].dependency)
    return ["READY",opened.ident,opened.generation,first.n,first.pts,list(reversed(path)),first.pixels]


def timeline(epoch=7):
    if epoch==8:
        return (LiveRecord(LIVE_SCOPE,8,OBS_CLOCK,0,1,"data",Frame(0,0,10,None,"R0")),)
    raw=frames("Q")
    positions=(1,2,4,5,7,8,10)
    return tuple(LiveRecord(LIVE_SCOPE,7,OBS_CLOCK,i,t,
                            "gap" if i==2 else "end" if i==6 else "data",
                            None if i in (2,6) else raw[i]) for i,t in enumerate(positions))


def live_open(records,epoch):
    end=False
    previous=-1
    for i,r in enumerate(records):
        need(not end,"live_receipt_after_end")
        need(r.scope==LIVE_SCOPE,"wrong_live_scope")
        need(r.epoch==epoch,"old_live_epoch")
        need(r.clock==OBS_CLOCK,"wrong_live_clock")
        need(r.n==i,"bad_live_sequence")
        need(type(r.arrival) is int and r.arrival>previous,"arrival_order")
        if r.kind=="gap":
            need(r.data is None,"gap_payload")
        elif r.kind=="end":
            need(r.data is None,"bad_end")
            end=True
        else:
            need(r.kind=="data" and isinstance(r.data,Frame) and r.data.n==i,"bad_live_sequence")
            need(r.data.dependency is None or r.data.dependency==i-1,"bad_dependency")
        previous=r.arrival
    return epoch,records


def window(opened,slot,retention):
    need(type(slot) is int and slot>=0,"negative_slot")
    need(type(retention) is int and retention>=1,"bad_retention")
    visible=[r for r in opened[1] if r.arrival<=slot]
    closed=visible[-1] if visible and visible[-1].kind=="end" else None
    kept=[r for r in visible if r.kind!="end"][-retention:]
    return visible,closed,kept


def validate_cursor(cursor):
    need(type(cursor.epoch) is int and cursor.epoch in (7,8),"wrong_epoch_request")
    need(type(cursor.next) is int and cursor.next>=0,"forged_cursor")


def follow(opened,slot,retention,cursor):
    validate_cursor(cursor)
    present,last,cache=window(opened,slot,retention)
    ids=[r.n for r in cache]
    def decision(status,new=None):
        return [status,cursor.next,ids], cursor if new is None else new
    if cursor.epoch!=opened[0]:
        return decision("EPOCH_CHANGED")
    if cursor.last is not None:
        need(type(cursor.last) is int and cursor.last==cursor.next-1 and
             any(r.n==cursor.last and r.kind=="data" for r in present),"unknown_cursor_ref")
    if ids and cursor.next<ids[0]:
        return decision("HISTORY_LOST")
    r=next((r for r in cache if r.n==cursor.next),None)
    if r is None:
        if last is not None:
            return decision("END" if cursor.next==last.n else "OUTSIDE_LIVE_CURSOR")
        return decision("PENDING")
    if r.kind=="gap":
        return decision("GAP",Cursor(cursor.epoch,cursor.next+1))
    if r.data.dependency is not None and r.data.dependency!=cursor.last:
        return decision("END_NO_ANCHOR" if last is not None else "WAIT_ANCHOR")
    return decision("READY",Cursor(cursor.epoch,cursor.next+1,cursor.next))


def reanchor(opened,slot,retention,cursor):
    validate_cursor(cursor)
    _,closed,cache=window(opened,slot,retention)
    if cursor.epoch!=opened[0]:
        return ["EPOCH_CHANGED",None,[]],cursor
    key=next((r.n for r in reversed(cache) if r.kind=="data" and
              r.data.dependency is None and r.n>=cursor.next),None)
    if key is None:
        return ["END_NO_ANCHOR" if closed is not None else "WAIT_ANCHOR",None,[]],cursor
    return ["REANCHORED",key,[cursor.next,key]],Cursor(cursor.epoch,key)


def grids(archive,ticks):
    ns,nf,na=0,0,0
    for target in range(-1,62):
        result=seek("replay",archive,target)
        if target<0 or target>60:
            need(result=="OUTSIDE","seek outside")
        elif target>50:
            need(result=="END","seek tail")
        else:
            first=(target+9)//10
            zone=0 if first<3 else 3
            need(result[3:6]==[first,first*10,list(range(zone,first+1))],"seek first")
        ns+=1
    arrivals=(1,2,4,5,7,8)
    for r,t,i in itertools.product(range(1,5),range(11),range(7)):
        heard=sum(v<=t for v in arrivals)
        floor=max(0,heard-r)
        expected=("HISTORY_LOST" if i<floor else "END" if i==6 and t>=10 else
                  "PENDING" if i>=heard else "GAP" if i==2 else
                  "READY" if i in (0,3) else "END_NO_ANCHOR" if t>=10 else "WAIT_ANCHOR")
        ans,_=follow(ticks,t,r,Cursor(7,i))
        need(ans==[expected,i,list(range(floor,heard))],"follow grid")
        nf+=1
    for r,t in itertools.product(range(1,5),range(11)):
        heard=sum(v<=t for v in arrivals)
        floor=max(0,heard-r)
        key=3 if floor<=3<heard else 0 if floor==0<heard else None
        got,_=reanchor(ticks,t,r,Cursor(7,0))
        absent="END_NO_ANCHOR" if t>=10 else "WAIT_ANCHOR"
        need(got==([absent,None,[]] if key is None else ["REANCHORED",key,[0,key]]),"anchor grid")
        na+=1
    return {"seek":ns,"follow":nf,"anchor":na}


def evidence():
    v4=asset("v4",4,"Q")
    v5=asset("v5",5,"Z")
    current=v4
    handle=open_archive("replay",current,4)
    before=seek("replay",handle,18)
    current=v5
    new=open_archive("replay",current,5)
    short=open_archive("replay",asset("cut4",4,"Q",size=3),4)
    p=live_open(timeline(),7)
    c=Cursor(7,0)
    trace=[]
    for i in range(11):
        ans,c=follow(p,i,2,c)
        trace.append([i,*ans[:2]])
    _,a=reanchor(p,7,2,Cursor(7,0))
    _,decoded=follow(p,7,2,a)
    resumed,after4=follow(p,7,2,decoded)
    live_clock="media-live:"+str(p[0])
    return {"replay":{"seek18":before,"seek25":seek("replay",handle,25),
             "seek18_after_alias_change":seek("replay",handle,18),
             "new_alias_seek18":seek("replay",new,18),
             "visible_unproved":open_archive("replay",asset("pending",5,"Z","VISIBLE_ONLY"),5),
             "end_bound":seek("replay",handle,60),"tail_no_next":seek("replay",handle,59),
             "outside":seek("replay",handle,61),
             "short_archive":{"last":seek("replay",short,19),"beyond":seek("replay",short,31)},
             "rows":rows_of(handle.rows),"digest":handle.digest},
            "live":{"trace":trace,"late_join":follow(p,7,2,Cursor(7,0))[0],
             "anchor_at7":reanchor(p,7,2,Cursor(7,0))[0],"anchor_at8":reanchor(p,8,2,Cursor(7,0))[0],
             "closed_no_anchor":reanchor(p,10,2,Cursor(7,0))[0],"closed_behind":follow(p,10,2,Cursor(7,0))[0],
             "cold_delta":follow(p,7,2,Cursor(7,4))[0],"retained_decoder":resumed,
             "old_ref_evicted":follow(p,8,1,after4)[0],
             "fresh_without_old_ref":follow(p,8,1,Cursor(7,5))[0],
             "live_seek":seek("live",None,18),"old_cursor_next_epoch":follow(live_open(timeline(8),8),1,2,Cursor(7,0))[0],
             "same_numeric_pts_different_domain":p[1][0].data.pts==handle.rows[0].pts and handle.clock!=live_clock,
             "media_clock":live_clock,"observation_clock":OBS_CLOCK},
            "grids":grids(handle,p)}


def reject(name):
    v=asset("v4",4,"Q")
    p=timeline()
    r=list(v.rows)
    q=list(p)
    archive_edits={"wrong_archive_scope":{"scope":"different"},
                   "wrong_archive_gen":{"generation":8},
                   "wrong_archive_digest":{"digest":"0"*64},"bad_index":{"index":()},
                   "wrong_clip":{"bounds":(0,61)},"wrong_storage_status":{"proof":"maybe"}}
    adjustments={"missing_anchor":(0,{"dependency":0}),"bad_dependency":(2,{"dependency":0}),
                 "overlap_pts":(1,{"pts":9}),"duplicate_frame":(1,{"n":0})}
    event_edits={"wrong_live_scope":(0,{"scope":"different"}),"old_live_epoch":(1,{"epoch":6}),
                 "wrong_live_clock":(0,{"clock":"asset:v4"}),"bad_live_sequence":(1,{"n":0}),
                 "arrival_order":(1,{"arrival":1}),"gap_payload":(2,{"data":r[2]}),
                 "bad_end":(6,{"data":r[0]})}
    try:
        if name in archive_edits:
            open_archive("replay",dc.replace(v,**archive_edits[name]),4)
        elif name in adjustments:
            i,edit=adjustments[name]
            r[i]=dc.replace(r[i],**edit)
            open_archive("replay",dc.replace(v,rows=tuple(r)),4)
        elif name=="wrong_mode":
            seek("hybrid",v,5)
        elif name=="wrong_target":
            seek("replay",open_archive("replay",v,4),True)
        elif name in event_edits:
            i,edit=event_edits[name]
            q[i]=dc.replace(q[i],**edit)
            live_open(tuple(q),7)
        elif name=="live_receipt_after_end":
            live_open(p+(dc.replace(p[0],n=7,arrival=11),),7)
        else:
            opts={"forged_cursor":(4,2,Cursor(7,-1)),"unknown_cursor_ref":(7,2,Cursor(7,4,0)),
                  "bad_retention":(4,0,Cursor(7,0)),"negative_slot":(-1,2,Cursor(7,0)),
                  "wrong_epoch_request":(4,2,Cursor(True,0))}
            follow(live_open(p,7),*opts[name])
    except ValueError as exc:
        if str(exc)==name:
            print("REJECT "+name)
            return 231+NEGATIVES.index(name)
        raise
    raise RuntimeError("negative accepted "+name)


if __name__=="__main__":
    args=sys.argv[1:]
    if args==["--evidence"]:
        print(json.dumps(evidence(),sort_keys=True,separators=(",",":")))
    elif len(args)==2 and args[0]=="--reject" and args[1] in NEGATIVES:
        raise SystemExit(reject(args[1]))
    else:
        raise SystemExit("usage: --evidence | --reject NAME")
