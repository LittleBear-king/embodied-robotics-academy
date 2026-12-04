"""LV091 synthetic objects only; no native media, network, clocks, or file data."""
import copy
import hashlib
import itertools
import json
import sys
from collections import Counter
from fractions import Fraction

SOURCE, VERSION = "synthetic-demo", 1
PROFILES = {"live": {"v":90000,"a":48000,"run":"capture-sim-1"},
            "replay":{"v":1000,"a":96000,"run":"replay-sim-1"}}
EXPECTED = {
    ("v",0,0):"data", ("v",0,1):"gap", ("v",0,2):"data", ("v",0,3):"switch",
    ("v",1,0):"data", ("v",1,1):"end",
    ("a",0,0):"data", ("a",0,1):"data", ("a",0,2):"unknown", ("a",0,3):"end",
}
KEYS = {"version","source","track","epoch","seq","kind","domain","time_den","pts","span",
        "reason","body","next_epoch","arrival"}
NEGATIVES = """unknown_profile wrong_version extra_field unknown_source wrong_track
missing_record duplicate_record bad_generation wrong_sequence bad_kind wrong_clock
wrong_timebase bad_pts bad_span incompatible_epoch noncontiguous video_layout video_extent
sample_range audio_layout channel_order sample_extent audio_rate metadata_for_end wrong_switch""".split()


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def domain(track, epoch):
    return f"media:{track}:{epoch}"


def picture(body):
    need(type(body) is tuple and len(body)==5,"video_layout")
    fmt,w,h,stride,values = body
    need(fmt=="Y8" and (w,h)==(3,2) and all(type(x) is int for x in (w,h,stride)) and w<=stride<=8,"video_layout")
    need(type(values) is tuple and len(values)==stride*h,"video_extent")
    need(all(type(v) is int and 0<=v<=255 for v in values),"sample_range")
    pixels = tuple(values[y*stride+x] for y in range(h) for x in range(w))
    return {"fmt":fmt,"size":[w,h],"pixels":pixels}


def sound(body, dur):
    need(type(body) is tuple and len(body)==6,"audio_layout")
    fmt,rate,layout,order,n,values=body
    need(fmt=="s16" and layout in ("interleaved","planar"),"audio_layout")
    need(rate==48000 and type(rate) is int,"audio_rate")
    need(order in (("L","R"),("R","L")),"channel_order")
    need(type(n) is int and 1<=n<=16 and type(values) is tuple and len(values)==2*n,"sample_extent")
    need(dur==Fraction(n,rate),"bad_span")
    need(all(type(v) is int and -32768<=v<=32767 for v in values),"sample_range")
    channels = (values[::2],values[1::2]) if layout=="interleaved" else (values[:n],values[n:])
    correct = [channels[order.index(x)] for x in ("L","R")]
    return {"fmt":fmt,"rate":rate,"channel_order":["L","R"],"frames":tuple(zip(*correct))}


def pack_image(active, stride, padding):
    return tuple(x for row in (active[:3],active[3:]) for x in row+(padding,)*(stride-3))


def pack_audio(frames, order, layout):
    lanes = [[pair["LR".index(label)] for pair in frames] for label in order]
    if layout=="interleaved":
        return tuple(x for pair in zip(*lanes) for x in pair)
    return tuple(x for lane in lanes for x in lane)


def encode_ticks(value,base):
    if value is None:
        return None
    ticks=value*base
    need(ticks.denominator==1,"unrepresentable fixture")
    return int(ticks)


def fixture(profile):
    p=PROFILES[profile]
    live=profile=="live"
    images=((10,20,30,40,50,60),(11,21,31,41,51,61),(0,)*6)
    recordings=(((2,-9),(4,-7),(6,-5),(8,-3)),((0,0),(0,0)))
    layout, order = ("interleaved",("L","R")) if live else ("planar",("R","L"))
    stride=4 if live else 3
    def image(n):
        return "Y8",3,2,stride,pack_image(images[n],stride,199+n)
    def pcm(n):
        frames=recordings[n]
        return "s16",48000,layout,order,len(frames),pack_audio(frames,order,layout)
    rows=[
        ("v",0,0,"data",Fraction(1,10),Fraction(1,50),None,image(0),None),
        ("a",0,0,"data",Fraction(1,10),Fraction(1,12000),None,pcm(0),None),
        ("v",0,1,"gap",Fraction(3,25),Fraction(1,50),"producer-gap",None,None),
        ("v",0,2,"data",Fraction(7,50),Fraction(1,50),None,image(1),None),
        ("a",0,1,"data",Fraction(1201,12000),Fraction(1,24000),None,pcm(1),None),
        ("v",0,3,"switch",None,None,None,None,1),
        ("v",1,0,"data",Fraction(0),Fraction(1,50),None,image(2),None),
        ("a",0,2,"unknown",Fraction(801,8000),Fraction(1,12000),"receipt-missing",None,None),
        ("v",1,1,"end",None,None,None,None,None),
        ("a",0,3,"end",None,None,None,None,None),
    ]
    output=[]
    for i,(tr,ep,seq,kind,pts,span,reason,body,nxt) in enumerate(rows):
        base=p[tr] if pts is not None else None
        arrival=("ingress-demo",500+7*i) if live and kind!="unknown" else None
        output.append(dict(version=VERSION,source=SOURCE,track=tr,epoch=ep,seq=seq,kind=kind,
                           domain=domain(tr,ep),time_den=base,pts=encode_ticks(pts,base),
                           span=encode_ticks(span,base),reason=reason,
                           body=body,next_epoch=nxt,arrival=arrival))
    return output


def header(rows):
    ids=[]
    for r in rows:
        need(set(r)==KEYS,"extra_field")
        need(type(r["version"]) is int and r["version"]==VERSION,"wrong_version")
        need(r["source"]==SOURCE,"unknown_source")
        need(r["track"] in ("v","a"),"wrong_track")
        allowed=(0,1) if r["track"]=="v" else (0,)
        need(type(r["epoch"]) is int and r["epoch"] in allowed,"bad_generation")
        need(type(r["seq"]) is int and r["seq"]>=0,"wrong_sequence")
        k=(r["track"],r["epoch"],r["seq"])
        need(r["kind"] in ("data","gap","unknown","switch","end"),"bad_kind")
        if k in EXPECTED:
            need(r["kind"]==EXPECTED[k],"bad_kind")
        ids.append(k)
    need(len(ids)==len(set(ids)),"duplicate_record")
    need(set(ids)==set(EXPECTED),"missing_record")


def timed(p,tr,r):
    need(type(r["time_den"]) is int and r["time_den"]==p[tr],"wrong_timebase")
    need(type(r["pts"]) is int and 0<=r["pts"]<=10_000_000,"bad_pts")
    need(type(r["span"]) is int and 0<r["span"]<=10_000_000,"bad_span")
    a=Fraction(r["pts"],r["time_den"])
    b=Fraction(r["span"],r["time_den"])
    return a,b


def normalize(profile,rows):
    need(profile in PROFILES,"unknown_profile")
    p=PROFILES[profile]
    header(rows)
    state={t:(0,0,None,False) for t in ("a","v")}
    normalized,origins=[],{}
    for r in rows:
        tr,g,seq,kind=(r[x] for x in ("track","epoch","seq","kind"))
        ep,step,edge,ended=state[tr]
        need(g==ep,"incompatible_epoch")
        need(not ended and seq==step,"wrong_sequence")
        need(r["domain"]==domain(tr,g),"wrong_clock")
        arrival=r["arrival"]
        need(arrival is None or
             (profile=="live" and type(arrival) is tuple and len(arrival)==2 and
              arrival[0]=="ingress-demo" and type(arrival[1]) is int and arrival[1]>=0),
             "bad_arrival")
        nxt,when,body=r["next_epoch"],None,None
        if kind in ("data","gap","unknown"):
            a,b=timed(p,tr,r)
            need(edge is None or a==edge,"noncontiguous")
            if tr=="v":
                need(b==Fraction(1,50),"bad_span")
            else:
                need((b*48000).denominator==1,"bad_span")
                need((a*48000).denominator==1,"bad_pts")
            need(nxt is None,"wrong_switch")
            when=[str(a),str(b)]
            if kind=="data":
                need(r["reason"] is None,"bad_reason")
                if tr=="v":
                    body=picture(r["body"])
                else:
                    body=sound(r["body"],b)
            else:
                need(r["body"] is None and r["reason"]=={"gap":"producer-gap","unknown":"receipt-missing"}[kind],
                     "bad_reason")
            state[tr]=(g,step+1,a+b,False)
        else:
            need(all(r[k] is None for k in ("pts","span","time_den","reason","body")),"metadata_for_end")
            if kind=="switch":
                need(type(nxt) is int and nxt==g+1,"wrong_switch")
                state[tr]=(nxt,0,None,False)
            else:
                need(nxt is None,"wrong_switch")
                state[tr]=(g,step+1,edge,True)
        key=(tr,g,seq)
        normalized.append({"version":VERSION,"source":SOURCE,"key":key,"kind":kind,
                           "media_domain":r["domain"],"when":when,"body":body,"reason":r["reason"],
                           "next_epoch":nxt})
        origins[key]={"adapter":profile,"run":p["run"],"arrival":arrival,"pts_ticks":r["pts"],
                      "time_den":r["time_den"]}
    need(all(r[3] for r in state.values()),"not_sealed")
    return sorted(normalized,key=lambda x:x["key"]),origins


def digest(rows):
    return hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def contrasts(live):
    padded=copy.deepcopy(live)
    changed=copy.deepcopy(live)
    for rows,index,value in ((padded,3,17),(changed,0,12)):
        fields=list(rows[0]["body"])
        pixels=list(fields[-1])
        pixels[index]=value
        fields[-1]=tuple(pixels)
        rows[0]["body"]=tuple(fields)
    grouped=sorted(live,key=lambda r:r["track"])
    return [digest(normalize("live",rows)[0]) for rows in (padded,changed,grouped)]


def grids():
    nt=nv=na=0
    for den,factor,t in itertools.product((1000,48000,90000),range(1,5),range(12)):
        a,b=timed({"v":den},"v",{"time_den":den,"pts":t,"span":1})
        c,e=timed({"v":den*factor},"v",{"time_den":den*factor,"pts":t*factor,"span":factor})
        need((a,b)==(c,e) and a*den==t,"time grid")
        nt+=1
    for stride,seed in itertools.product(range(3,7),range(12)):
        rows=tuple(tuple(20*y+seed+x if x<3 else 255 for x in range(stride)) for y in range(2))
        raw=rows[0]+rows[1]
        expected=(seed,seed+1,seed+2,seed+20,seed+21,seed+22)
        need(picture(("Y8",3,2,stride,raw))["pixels"]==expected,"video grid")
        nv+=1
    for layout,order,n,s in itertools.product(("planar","interleaved"),(("L","R"),("R","L")),
                                                range(1,5),range(5)):
        left=tuple(s+i for i in range(n))
        right=tuple(-10-s-i for i in range(n))
        a,b=(left,right) if order[0]=="L" else (right,left)
        raw=tuple(a[i//2] if i%2==0 else b[(i-1)//2] for i in range(2*n)) if layout=="interleaved" else a+b
        need(sound(("s16",48000,layout,order,n,raw),Fraction(n,48000))["frames"]==
             tuple((s+i,-10-s-i) for i in range(n)),"audio grid")
        na+=1
    return {"time":nt,"video":nv,"audio":na}


def evidence():
    live=fixture("live")
    a,o1=normalize("live",live)
    b,o2=normalize("replay",fixture("replay"))
    pad,test,ordering=contrasts(live)
    return {"canonical":a,"counts":dict(Counter(r["kind"] for r in a)),
            "canonical_sha256":digest(a),"replay_digest":digest(b),"padding_digest":pad,
            "changed_digest":test,"interleaving_digest":ordering,
            "origins":{"live":{"video0":o1[("v",0,0)]},"replay":{"video0":o2[("v",0,0)]}},
            "grids":grids()}


def reject(name):
    rows=fixture("live")
    profile="live"
    first=rows[0]
    a=rows[1]
    edits={"wrong_version":("version",2),"unknown_source":("source","different"),
           "wrong_track":("track","other"),"bad_generation":("epoch",2),
           "bad_kind":("kind","gap"),"wrong_clock":("domain","ingress-demo"),
           "wrong_timebase":("time_den",1000),"bad_pts":("pts",True),"bad_span":("span",0)}
    try:
        if name=="unknown_profile":
            profile="unregistered"
        elif name=="extra_field":
            first["guessed_time"]=0
        elif name in edits:
            key,value=edits[name]
            first[key]=value
        elif name=="missing_record":
            rows.pop(2)
        elif name=="duplicate_record":
            rows.append(first.copy())
        elif name=="wrong_sequence":
            rows[0],rows[2]=rows[2],rows[0]
        elif name=="incompatible_epoch":
            rows[5],rows[6]=rows[6],rows[5]
        elif name=="noncontiguous":
            rows[2]["pts"]+=1
        elif name in ("video_layout","video_extent","sample_range"):
            body=list(first["body"])
            if name=="video_layout":
                body[3]=2
            elif name=="video_extent":
                body[-1]=body[-1][:-1]
            else:
                body[-1]=(256,)+body[-1][1:]
            first["body"]=tuple(body)
        elif name in ("audio_layout","channel_order","sample_extent","audio_rate"):
            body=list(a["body"])
            pos,value={"audio_layout":(2,"guess"),
                       "channel_order":(3,("L","L")),"sample_extent":(4,8),
                       "audio_rate":(1,44100)}[name]
            body[pos]=value
            a["body"]=tuple(body)
        elif name=="metadata_for_end":
            rows[-1]["pts"]=0
        elif name=="wrong_switch":
            rows[5]["next_epoch"]=0
        normalize(profile,rows)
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
