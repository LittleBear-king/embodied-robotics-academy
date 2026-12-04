"""LV043: compare PTS and DTS from owned tiny MP4 and Matroska files."""
import argparse
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

N,W,H=12,32,32
FRAME_BYTES=1536
NEGATIVES={
    "pts-as-dts":"DECODE_ORDER","sort-packets-by-pts":"DECODE_ORDER",
    "zero-fill-missing":"UNKNOWN_DTS","negative-as-corrupt":"SIGNED_TIME",
    "same-number-wrong-axis":"AXIS_MISMATCH","borrowed-position":"LOCATION_SCOPE",
    "sample-time-as-latency":"WALL_CLOCK_UNMEASURED",
    "presentation-copy-packet-order":"DISPLAY_ORDER",
    "duplicated-display-slot":"PACKET_COVERAGE","assume-no-hit-on-unknown":"LOOKUP_UNPROVED",
}


class Reject(Exception):
    pass


def require(ok,why):
    if not ok:
        raise Reject(why)


def native(ok,why):
    if not ok:
        raise RuntimeError(why)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def run(exe,args,work):
    r=subprocess.run([exe,*args],cwd=work,stdin=subprocess.DEVNULL,capture_output=True,
                     timeout=10,env=dict(os.environ,LC_ALL="C"),check=False)
    native(r.returncode==0 and not r.stderr.strip(),
           f"{Path(exe).name} {r.returncode}: {r.stderr.decode(errors='replace').strip()}")
    return r.stdout


def encode(ffmpeg,work,filename,bframes):
    run(ffmpeg,["-v","error","-nostdin","-protocol_whitelist","file",
                "-f","rawvideo","-video_size","32x32","-pixel_format","yuv420p",
                "-framerate","25","-i","own.yuv","-map","0:v:0","-c:v","libx264",
                "-threads:v","1","-crf","12","-x264-params",
                f"keyint=6:min-keyint=6:open-gop=0:scenecut=0:bframes={bframes}:b-adapt=0",
                "-fflags","+bitexact","-video_track_timescale","1000","-f","mp4",filename],work)


def to_ms(n,base):
    if n is None:
        return None
    val=Fraction(int(n))*Fraction(base)*1000
    native(val.denominator==1,"FIXTURE_TIME_GRID")
    return int(val)


def probe(ffprobe,work,name,fmt,*args):
    return json.loads(run(ffprobe,["-v","error","-protocol_whitelist","file","-format_whitelist",fmt,
                                  "-select_streams","v:0",*args,"-of","json","-i",name],work))


def read_pixels(ffmpeg,work,name,fmt):
    b=run(ffmpeg,["-v","error","-nostdin","-protocol_whitelist","file",
                  "-format_whitelist",fmt,"-i",name,"-map","0:v:0","-fps_mode","passthrough",
                  "-pix_fmt","yuv420p","-f","rawvideo","pipe:1"],work)
    native(len(b)==FRAME_BYTES*N,"RAW_COVERAGE")
    marks=[]
    for i in range(N):
        row=b[i*FRAME_BYTES:i*FRAME_BYTES+W*H]
        mean=(sum(row)+len(row)//2)//len(row)
        mark=(mean-20+6)//12
        native(0<=mark<N and max(abs(z-(20+12*mark)) for z in row)<=3,"LUMA_MARKER")
        marks.append(mark)
    return marks


def inspect(ffmpeg,ffprobe,work,name,scope,fmt,source):
    d=probe(ffprobe,work,name,fmt,"-show_streams","-show_packets","-show_data_hash","sha256",
            "-show_entries","stream=index,codec_name,width,height,time_base"
            ":packet=stream_index,pts,dts,size,pos,duration,data_hash")
    st,=d["streams"]
    native((st["index"],st["codec_name"],st["width"],st["height"])==(0,"h264",W,H),"STREAM")
    base=st["time_base"]
    file=(work/name).read_bytes()
    native(0<len(file)<65536,"FILE_BOUND")
    ps=[]
    for i,p in enumerate(d["packets"]):
        native(p["stream_index"]==0 and 0<=int(p["pos"])<len(file),"LOCATION")
        pts,dts=to_ms(p.get("pts"),base),to_ms(p.get("dts"),base)
        digest=p["data_hash"].removeprefix("SHA256:")
        native(re.fullmatch("[0-9a-f]{64}",digest),"PACKET_HASH")
        ps.append({"ordinal":i,"raw_pts":p.get("pts"),"raw_dts":p.get("dts"),
                   "pts_ms":pts,"dts_ms":dts,"bytes":int(p["size"]),"pos":int(p["pos"]),
                   "duration_ms":to_ms(p.get("duration"),base),"sha":digest,
                   "gap_ms":None if dts is None or pts is None else pts-dts})
    df=probe(ffprobe,work,name,fmt,"-show_frames","-show_entries",
             "frame=best_effort_timestamp,pict_type")
    marks=read_pixels(ffmpeg,work,name,fmt)
    native(len(marks)==len(df["frames"])==N,"FRAME_SCOPE")
    fs=[{"marker":i,"pts_ms":to_ms(f["best_effort_timestamp"],base),
         "picture_type":f["pict_type"],"witness":"decoded_luma"}
        for i,f in zip(marks,df["frames"])]
    r={"scope":scope,"file_sha256":sha(file),"input_sha256":source,"time_base":base,
       "packets":ps,"frames":fs,"wall_clock_measured":False}
    audit(r)
    return r


def audit(r):
    ps=r["packets"]
    require(sorted(p["pts_ms"] for p in ps)==[40*i for i in range(N)],"PACKET_COVERAGE")
    require(all((p["raw_dts"] is None)==(p["dts_ms"] is None)
                and (p["dts_ms"] is None)==(p["gap_ms"] is None) for p in ps),"UNKNOWN_DTS")
    ds=[p["dts_ms"] for p in ps if p["dts_ms"] is not None]
    require(all(a<b for a,b in zip(ds,ds[1:])) and
            [p["ordinal"] for p in ps]==list(range(N)),"DECODE_ORDER")
    require([f["pts_ms"] for f in r["frames"]]==[40*i for i in range(N)],"DISPLAY_ORDER")
    require([f["marker"] for f in r["frames"]]==list(range(N)),"DISPLAY_ORDER")
    require(all(p["bytes"]>0 and p["duration_ms"]==40 for p in ps),"PACKET_SPAN")


def locate(r,axis,k):
    field={"PTS":"pts_ms","DTS":"dts_ms"}[axis]
    hit=[x for x in r["packets"] if x[field]==k]
    require(len(hit)<=1,"PACKET_COVERAGE")
    unknown=[x["ordinal"] for x in r["packets"] if x[field] is None]
    packet=hit[0] if hit else None
    return {"scope":r["scope"],"asset_sha256":r["file_sha256"],"axis":axis,"key_ms":k,
            "unknown_ordinals":unknown,"hit_ordinal":packet["ordinal"] if packet else None,
            "pos":packet["pos"] if packet else None,"paired_pts_ms":packet["pts_ms"] if packet else None,
            "paired_dts_ms":packet["dts_ms"] if packet else None,
            "state":"OBSERVED" if packet else "UNPROVED" if unknown else "ABSENT"}


def validate_locator(r,axis,proof):
    require(proof["scope"]==r["scope"] and proof["asset_sha256"]==r["file_sha256"],
            "LOCATION_SCOPE")
    require(proof["axis"]==axis,"AXIS_MISMATCH")
    require(locate(r,axis,proof["key_ms"])==proof,"LOCATION_SCOPE")


def evidence(ffmpeg,ffprobe,work):
    source=b"".join(bytes((20+12*i,))*(W*H)+bytes((128,))*(W*H//2) for i in range(N))
    (work/"own.yuv").write_bytes(source)
    encode(ffmpeg,work,"ordered.mp4",0)
    encode(ffmpeg,work,"reordered.mp4",2)
    run(ffmpeg,["-v","error","-nostdin","-protocol_whitelist","file",
                "-copyts","-f","mov","-i","reordered.mp4","-map","0:v:0","-c","copy",
                "-avoid_negative_ts","disabled","-fflags","+bitexact","-f","matroska","wrapped.mkv"],work)
    s=sha(source)
    r={k:inspect(ffmpeg,ffprobe,work,name,k,f,s) for k,name,f in
       (("ordered","ordered.mp4","mov"),("reordered","reordered.mp4","mov"),
        ("wrapped","wrapped.mkv","matroska"))}
    tasks=(("ordered","DTS",0),("reordered","PTS",0),("reordered","DTS",0),
           ("reordered","PTS",120),("wrapped","PTS",0),("wrapped","DTS",-40),
           ("reordered","DTS",-40),("reordered","PTS",20))
    r["queries"]=[locate(r[k],axis,query) for k,axis,query in tasks]
    for item in r["queries"]:
        validate_locator(r[item["scope"]],item["axis"],item)
    return r


def negative(r,name):
    m,b=(r[k] for k in ("wrapped","reordered"))
    if name=="pts-as-dts":
        for p in b["packets"]:
            p["dts_ms"]=p["pts_ms"]
            p["gap_ms"]=0
        audit(b)
    elif name=="sort-packets-by-pts":
        b["packets"].sort(key=lambda p:p["pts_ms"])
        audit(b)
    elif name=="zero-fill-missing":
        m["packets"][0]["dts_ms"]=0
        m["packets"][0]["gap_ms"]=0
        audit(m)
    elif name=="negative-as-corrupt":
        require(b["packets"][0]["dts_ms"]>=0,"SIGNED_TIME")
    elif name=="same-number-wrong-axis":
        validate_locator(b,"DTS",locate(b,"PTS",0))
    elif name=="borrowed-position":
        validate_locator(m,"PTS",locate(b,"PTS",0))
    elif name=="sample-time-as-latency":
        require(b["wall_clock_measured"],"WALL_CLOCK_UNMEASURED")
    elif name=="presentation-copy-packet-order":
        for f,p in zip(b["frames"],b["packets"]):
            f["pts_ms"]=p["pts_ms"]
        audit(b)
    elif name=="duplicated-display-slot":
        b["packets"][-1]["pts_ms"]=b["packets"][-2]["pts_ms"]
        audit(b)
    elif name=="assume-no-hit-on-unknown":
        require(locate(m,"DTS",-40)["state"]=="ABSENT","LOOKUP_UNPROVED")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--evidence",action="store_true")
    g.add_argument("--reject",choices=NEGATIVES)
    args=p.parse_args()
    ffmpeg,ffprobe=(shutil.which(k) for k in ("ffmpeg","ffprobe"))
    if not ffmpeg or not ffprobe:
        p.exit(69,"NATIVE UNAVAILABLE (not verified): need ffmpeg and ffprobe\n")
    ffmpeg,ffprobe=(str(Path(k).resolve()) for k in (ffmpeg,ffprobe))
    try:
        with tempfile.TemporaryDirectory(prefix="lv043-owned-") as path:
            r=evidence(ffmpeg,ffprobe,Path(path))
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
    except (Reject,RuntimeError,OSError,ValueError,KeyError,subprocess.TimeoutExpired) as exc:
        p.exit(70,f"EXPERIMENT ERROR {exc}\n")


if __name__=="__main__":
    raise SystemExit(main())
