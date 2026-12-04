"""LV042: bounded native MP4 probe on our own valid H.264 grey blocks."""
import argparse
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

N,W,H=18,32,32
FRAME_BYTES=1536
NEGATIVES = {
    "intra-as-idr":"IDR_NOT_WITNESSED","flag-as-idr":"IDR_NOT_WITNESSED",
    "idr-without-configuration":"CONFIG_UNPROVED","anchor-as-target":"EXACT_POSITION_NOT_PROVED",
    "offset-from-other-file":"LOCATION_SCOPE","packet-count-as-display-order":"PRESENTATION_ORDER",
    "same-pts-repeated-packet":"PACKET_IDENTITY","only-key-table-as-frame-proof":"PICTURE_PROOF",
    "position-as-universal-offset":"POSITION_SEMANTICS",
    "first-frame-as-no-preroll":"PREROLL_UNPROVED",
}


class Reject(Exception):
    pass


def require(ok,why):
    if not ok:
        raise Reject(why)


def native(ok,why):
    if not ok:
        raise RuntimeError(why)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def invoke(exe,args,root):
    r=subprocess.run([exe,*args],cwd=root,stdin=subprocess.DEVNULL,capture_output=True,
                     timeout=10,env=dict(os.environ,LC_ALL="C"),check=False)
    native(r.returncode==0 and not r.stderr.strip(),
           f"{Path(exe).name} {r.returncode}: {r.stderr.decode(errors='replace').strip()}")
    return r.stdout


def partition(root,ffmpeg,name,open_gop):
    invoke(ffmpeg,["-v","error","-nostdin","-protocol_whitelist","file",
                   "-f","rawvideo","-pixel_format","yuv420p","-video_size","32x32",
                   "-framerate","25","-i","own.yuv","-map","0:v:0","-c:v","libx264",
                   "-threads:v","1","-crf","12","-x264-params",
                   f"keyint=6:min-keyint=6:scenecut=0:open-gop={int(open_gop)}:bframes=2:b-adapt=0",
                   "-fflags","+bitexact","-video_track_timescale","1000","-f","mp4",name],root)
    native(0<(root/name).stat().st_size<65536,"OWNED_CONTAINER_SIZE")


def from_dump(text):
    b=bytearray()
    for line in text.splitlines():
        if not line.strip():
            continue
        offset,sep,tx=line.partition(":")
        native(sep and int(offset,16)==len(b),"HEX_OFFSET")
        chunks=tx.lstrip().split("  ",1)
        native(len(chunks)==2,"HEX_WINDOW")
        b.extend(bytes.fromhex(chunks[0]))
    return bytes(b)


def config(data):
    native(7<=len(data)<=4096 and data[0]==1,"AVCC_RECORD")
    nbytes=(data[4]&3)+1
    native(nbytes==4,"FIXTURE_NAL_WIDTH")
    off=6

    def array(n,kind):
        nonlocal off
        for _ in range(n):
            native(off+2<=len(data),"AVCC_LENGTH")
            size=int.from_bytes(data[off:off+2],"big")
            off+=2
            native(1<=size<=len(data)-off and data[off]&31==kind,"PARAMETER_SET")
            off+=size

    sps=data[5]&31
    array(sps,7)
    native(off<len(data),"AVCC_PPS_COUNT")
    pps=data[off]
    off+=1
    array(pps,8)
    native(sps>0 and pps>0,"FIXTURE_PARAMETER_SETS")
    return nbytes, {"sps":sps,"pps":pps}


def nals(data,width):
    off=0
    out=[]
    while off<len(data):
        native(off+width<=len(data),"NAL_LENGTH")
        size=int.from_bytes(data[off:off+width],"big")
        off+=width
        native(1<=size<=len(data)-off,"NAL_RANGE")
        head=data[off]
        native(not(head&128),"NAL_HEADER")
        out.append(head&31)
        off+=size
    native(bool(out) and off==len(data),"NAL_COVERAGE")
    return out


def to_ms(v,base):
    ms=Fraction(int(v))*Fraction(base)*1000
    native(ms.denominator==1,"MEDIA_GRID")
    return int(ms)


def marker(data):
    native(len(data)==FRAME_BYTES,"RAW_PICTURE_SIZE")
    y=data[:W*H]
    mean=(sum(y)+len(y)//2)//len(y)
    k=(mean-24+5)//10
    native(0<=k<N and all(abs(x-(24+10*k))<=3 for x in y),"LUMA_PROOF")
    return k


def probe(ffprobe,root,name,*opts):
    return json.loads(invoke(ffprobe,["-v","error","-protocol_whitelist","file",
                       "-format_whitelist","mov","-select_streams","v:0",*opts,
                       "-of","json","-i",name],root))


def video(ffmpeg,root,name,seek=None):
    args=["-v","error","-nostdin","-protocol_whitelist","file","-format_whitelist","mov"]
    if seek is not None:
        args+=["-ss",f"{seek//1000}.{seek%1000:03d}"]
    args+=["-i",name,"-map","0:v:0","-fps_mode","passthrough","-pix_fmt","yuv420p"]
    if seek is not None:
        args+=["-frames:v","1"]
    data=invoke(ffmpeg,[*args,"-f","rawvideo","pipe:1"],root)
    native(len(data)==FRAME_BYTES*(1 if seek is not None else N),"VIDEO_OUTPUT_BOUND")
    return [marker(data[i:i+FRAME_BYTES]) for i in range(0,len(data),FRAME_BYTES)]


def inspect(ffmpeg,ffprobe,root,name,source):
    d=probe(ffprobe,root,name,"-show_streams","-show_packets","-show_data",
          "-show_entries","stream=codec_name,time_base,extradata,width,height"
          ":packet=pts,flags,size,pos,data")
    st,=d["streams"]
    native((st["codec_name"],st["width"],st["height"])==("h264",W,H),"TRACK")
    base=st["time_base"]
    width,configuration=config(from_dump(st["extradata"]))
    asset=(root/name).read_bytes()
    rows=[]
    for pkt in d["packets"]:
        raw=from_dump(pkt["data"])
        pos=int(pkt["pos"])
        native(len(raw)==int(pkt["size"]) and 0<=pos<len(asset),"PACKET_BOUND")
        point=to_ms(pkt["pts"],base)
        native(point%40==0 and 0<=point<40*N,"FIXTURE_PTS")
        rows.append({"slot":point//40,"pts_ms":point,"pos":pos,"sha":sha(raw),
                     "container_key":"K" in pkt["flags"],"nal_types":nals(raw,width)})
    m=probe(ffprobe,root,name,"-show_frames","-show_entries",
            "frame=key_frame,pict_type,best_effort_timestamp")
    pixels=video(ffmpeg,root,name)
    native(len(m["frames"])==len(pixels)==N,"FRAME_REPORT")
    frames=[{"slot":i,"pts_ms":to_ms(f["best_effort_timestamp"],base),
             "key_frame":bool(f["key_frame"]),"picture_type":f["pict_type"],
             "marker":pixels[i],"proof":"decoded_luma"}
            for i,f in enumerate(m["frames"])]
    r={"asset_sha256":sha(asset),"input_sha256":source,"time_base":base,"asset":name,
       "configuration":configuration,"nal_length_bytes":width,"packets":rows,"frames":frames,
       "intra_slots":[f["slot"] for f in frames if f["picture_type"]=="I"],
       "key_slots":sorted(p["slot"] for p in rows if p["container_key"]),
       "idr_slots":sorted(p["slot"] for p in rows if 5 in p["nal_types"])}
    audit(r)
    return r


def audit(report):
    require(sorted(x["slot"] for x in report["packets"])==list(range(N)),"PACKET_IDENTITY")
    require([x["pts_ms"] for x in report["frames"]]==[40*i for i in range(N)],
            "PRESENTATION_ORDER")
    require(all(x["proof"]=="decoded_luma" and x["marker"]==x["slot"]
                for x in report["frames"]),"PICTURE_PROOF")


def witnessed_idr(report,slot):
    row=next(p for p in report["packets"] if p["slot"]==slot)
    require(5 in row["nal_types"],"IDR_NOT_WITNESSED")
    require(report["configuration"]["sps"]>0 and report["configuration"]["pps"]>0,
            "CONFIG_UNPROVED")


def locate(ffmpeg,ffprobe,root,report,request):
    name=report["asset"]
    secs=f"{request//1000}.{request%1000:03d}"
    d=probe(ffprobe,root,name,"-read_intervals",secs+"%+#1","-show_packets","-show_entries",
            "packet=pts,pos,flags")
    p,=d["packets"]
    point=to_ms(p["pts"],report["time_base"])
    slot=point//40
    original=next(x for x in report["packets"] if x["slot"]==slot)
    native(original["pos"]==int(p["pos"]) and point==original["pts_ms"] and
           original["container_key"] and "K" in p["flags"],"SEEK_ANCHOR")
    witnessed_idr(report,slot)
    measured,=video(ffmpeg,root,name,seek=request)
    frame=report["frames"][measured]
    result={"request_ms":request,"observed_anchor_slot":slot,"anchor_pts_ms":point,
            "anchor_pos":original["pos"],"recovered_marker":measured,
            "recovered_frame_ms":frame["pts_ms"],"scope_sha256":report["asset_sha256"],
            "offset_semantics":"own_container","internal_preroll_measured":False}
    exact(report,result)
    return result


def exact(report,record):
    require(record["scope_sha256"]==report["asset_sha256"],"LOCATION_SCOPE")
    require(record["offset_semantics"]=="own_container","POSITION_SEMANTICS")
    k=record["recovered_marker"]
    require(type(k) is int and 0<=k<len(report["frames"]) and
            report["frames"][k]["pts_ms"]==record["request_ms"]
            and record["recovered_frame_ms"]==record["request_ms"],"EXACT_POSITION_NOT_PROVED")


def evidence(ffmpeg,ffprobe,root):
    seq=b"".join(bytes((24+10*i,))*(W*H)+bytes((128,))*(W*H//2) for i in range(N))
    (root/"own.yuv").write_bytes(seq)
    partition(root,ffmpeg,"closed.mp4",False)
    partition(root,ffmpeg,"open.mp4",True)
    c=inspect(ffmpeg,ffprobe,root,"closed.mp4",sha(seq))
    o=inspect(ffmpeg,ffprobe,root,"open.mp4",sha(seq))
    locations=[locate(ffmpeg,ffprobe,root,c,t) for t in (40,280,520)]
    return {"closed":c,"open":o,"locations":locations}


def negative(r,name):
    c,o,d=r["closed"],r["open"],r["locations"][1]
    if name in ("intra-as-idr","flag-as-idr"):
        witnessed_idr(o,6 if name=="intra-as-idr" else 12)
    elif name=="idr-without-configuration":
        c["configuration"]["pps"]=0
        witnessed_idr(c,6)
    elif name=="anchor-as-target":
        d["recovered_marker"]=None
        exact(c,d)
    elif name=="offset-from-other-file":
        exact(o,d)
    elif name=="packet-count-as-display-order":
        for f,p in zip(c["frames"],c["packets"]):
            f["pts_ms"]=p["pts_ms"]
        audit(c)
    elif name=="same-pts-repeated-packet":
        c["packets"][-1]["slot"]=c["packets"][-2]["slot"]
        audit(c)
    elif name=="only-key-table-as-frame-proof":
        c["frames"][6]["proof"]="key_table"
        audit(c)
    elif name=="position-as-universal-offset":
        d["offset_semantics"]="universal"
        exact(c,d)
    elif name=="first-frame-as-no-preroll":
        require(d["internal_preroll_measured"],"PREROLL_UNPROVED")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--evidence",action="store_true")
    g.add_argument("--reject",choices=NEGATIVES)
    args=p.parse_args()
    ffmpeg,ffprobe=(shutil.which(n) for n in ("ffmpeg","ffprobe"))
    if not ffmpeg or not ffprobe:
        p.exit(69,"NATIVE UNAVAILABLE (not verified): need ffmpeg and ffprobe\n")
    ffmpeg,ffprobe=(str(Path(s).resolve()) for s in (ffmpeg,ffprobe))
    try:
        with tempfile.TemporaryDirectory(prefix="lv042-owned-") as directory:
            r=evidence(ffmpeg,ffprobe,Path(directory))
            if args.evidence:
                print(json.dumps(r,sort_keys=True,separators=(",",":")))
                return 0
            try:
                negative(r,args.reject)
            except Reject as exc:
                if str(exc)==NEGATIVES[args.reject]:
                    print(f"REJECT {args.reject} {exc}")
                    return 241+tuple(NEGATIVES).index(args.reject)
                raise
            p.exit(1,f"UNEXPECTED ACCEPT {args.reject}\n")
    except (Reject,RuntimeError,OSError,ValueError,KeyError,StopIteration,subprocess.TimeoutExpired) as exc:
        p.exit(70,f"EXPERIMENT ERROR {exc}\n")


if __name__=="__main__":
    raise SystemExit(main())
