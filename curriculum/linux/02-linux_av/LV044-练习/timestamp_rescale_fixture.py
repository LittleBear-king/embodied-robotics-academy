"""LV044: owned non-integral video time grid, native remux and bounded rational math."""
import argparse
import ctypes as C
from fractions import Fraction
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

N=12
START=(1,30000)
DEST=(1,1000)
BASES=(START,DEST,(1001,30000),(1,90000),(3,2000))
NATIVE_MODES=(0,1,2,3,5)  # FFmpeg 6.1 AVRounding: zero, inf, down, up, near_inf.
PASS_MINMAX=8192
I64MIN=-(1<<63)
I64MAX=(1<<63)-1
NEGATIVES={
    "rounded-spans-summed":"ENDPOINT_MISMATCH","truncate-as-nearest":"ROUNDING_POLICY",
    "unknown-as-zero":"UNKNOWN_NOT_ZERO","sentinel-as-number":"SENTINEL_NOT_TIME",
    "input-rate-as-origin":"ORIGIN_UNPROVED","two-source-ticks-as-one-identity":"QUANTIZED_COLLISION",
    "position-transplant":"LOCATION_SCOPE","stale-base":"TIME_BASE",
    "exact-roundtrip":"ROUNDTRIP_LOSS","preserve-display-as-file-bytes":"ARTIFACT_MISMATCH",
}


class Reject(Exception):
    pass


def require(ok,why):
    if not ok:
        raise Reject(why)


def native(ok,why):
    if not ok:
        raise RuntimeError(why)


class Rational(C.Structure):
    _fields_=[("num",C.c_int),("den",C.c_int)]


def api():
    util=C.CDLL("libavutil.so.58")
    ver=util.avutil_version
    ver.restype,ver.argtypes=C.c_uint,()
    native(ver()>>16==58 and C.sizeof(Rational)==8,"AVRATIONAL_ABI")
    f=util.av_rescale_q_rnd
    f.restype,f.argtypes=C.c_int64,(C.c_int64,Rational,Rational,C.c_int)

    def convert(value,left,right,mode=5):
        native(mode in NATIVE_MODES or mode==(5|PASS_MINMAX),"ROUND_MODE")
        native(type(value) is int and I64MIN<=value<=I64MAX and
               all(0<n<=1000000 for n in (*left,*right)),"MODEL_DOMAIN")
        return f(value,Rational(*left),Rational(*right),mode)

    return convert


def reference(q,mode):
    floor=math.floor(q)
    ceil=math.ceil(q)
    if mode==0:
        return math.trunc(q)
    if mode==1:
        return ceil if q>=0 else floor
    if mode==2:
        return floor
    if mode==3:
        return ceil
    if q-floor < ceil-q:
        return floor
    if ceil-q < q-floor:
        return ceil
    return ceil if q>=0 else floor


def value(t):
    if t is None:
        return None
    require(t not in (I64MIN,I64MAX),"SENTINEL_NOT_TIME")
    return t


def convert_time(convert,t,left,right):
    q=value(t)
    return None if q is None else convert(q,left,right)


def run(exe,args,work):
    p=subprocess.run([exe,*args],cwd=work,stdin=subprocess.DEVNULL,capture_output=True,
                     timeout=10,env=dict(os.environ,LC_ALL="C"),check=False)
    native(p.returncode==0 and not p.stderr.strip(),
           f"{Path(exe).name} {p.returncode}: {p.stderr.decode(errors='replace').strip()}")
    return p.stdout


def make(ffmpeg,work):
    raw=b"".join(bytes((32+12*i,))*256+b"\x80"*128 for i in range(N))
    (work/"own.yuv").write_bytes(raw)
    run(ffmpeg,["-v","error","-nostdin","-protocol_whitelist","file",
                "-f","rawvideo","-video_size","16x16","-pixel_format","yuv420p",
                "-framerate","30000/1001","-i","own.yuv","-map","0:v:0","-c:v","libx264",
                "-threads:v","1","-crf","12","-x264-params","bframes=0:scenecut=0",
                "-video_track_timescale","30000","-fflags","+bitexact","-f","mp4","source.mp4"],work)
    run(ffmpeg,["-v","error","-nostdin","-protocol_whitelist","file","-copyts",
                "-f","mov","-i","source.mp4","-map","0:v:0","-c","copy",
                "-avoid_negative_ts","disabled","-fflags","+bitexact","-f","matroska","target.mkv"],work)


def inspect(ffprobe,work,asset,fmt,scope):
    file=(work/asset).read_bytes()
    native(0<len(file)<65536,"FILE_BOUND")
    x=json.loads(run(ffprobe,["-v","error","-protocol_whitelist","file","-format_whitelist",fmt,
                             "-select_streams","v:0","-show_streams","-show_packets",
                             "-show_data_hash","sha256","-show_entries",
                             "stream=index,codec_name,time_base,width,height,avg_frame_rate:"
                             "packet=stream_index,pts,dts,pos,duration,size,data_hash",
                             "-of","json","-i",asset],work))
    s,=x["streams"]
    native((s["index"],s["codec_name"],s["width"],s["height"])==(0,"h264",16,16),"STREAM")
    rows=[]
    for j,p in enumerate(x["packets"]):
        pos,size=int(p["pos"]),int(p["size"])
        h=p["data_hash"].removeprefix("SHA256:")
        native(p["stream_index"]==0 and 0<=pos<len(file) and size>0 and
               re.fullmatch("[a-f0-9]{64}",h),"PACKET_BOUND")
        rows.append({"ordinal":j,"pts":p.get("pts"),"dts":p.get("dts"),
                     "duration":p.get("duration"),"pos":pos,"bytes":size,"sha":h})
    return {"scope":scope,"base":s["time_base"],"nominal_rate":s["avg_frame_rate"],
            "original_clock_anchor":None,"file_sha256":hashlib.sha256(file).hexdigest(),
            "packets":rows}


def packet_pairs(convert,a,b):
    require(a["base"]=="1/30000" and b["base"]=="1/1000","TIME_BASE")
    require(len(a["packets"])==len(b["packets"])==N,"PACKET_COUNT")
    rows=[]
    for x,y in zip(a["packets"],b["packets"]):
        require(x["ordinal"]==y["ordinal"] and x["bytes"]==y["bytes"] and x["sha"]==y["sha"],
                "PACKET_IDENTITY")
        exact=Fraction(x["pts"],30)
        good=convert_time(convert,x["pts"],START,DEST)
        require(y["pts"]==good,"ROUNDING_POLICY")
        rows.append({"ordinal":x["ordinal"],"from_tick":x["pts"],"to_tick":y["pts"],
                     "ideal_ms":str(exact),"error_ms":str(y["pts"]-exact),
                     "roundtrip_ticks":convert(y["pts"],DEST,START),
                     "source_pos":x["pos"],"target_pos":y["pos"]})
    return rows


def location(r,ordinal):
    p=r["packets"][ordinal]
    return {"scope":r["scope"],"file_sha256":r["file_sha256"],"ordinal":ordinal,
            "pos":p["pos"],"base":r["base"],"timestamp":p["pts"]}


def bind(r,ticket):
    require(ticket==location(r,ticket["ordinal"]),"LOCATION_SCOPE")


def unique(nums):
    require(len(nums)==1,"QUANTIZED_COLLISION")
    return nums[0]


def duration(convert):
    starts=[convert(1001*k,START,DEST) for k in range(N+1)]
    return {"one_tick_span":1001,"one_rounded_ms":convert(1001,START,DEST),
            "sum_each_ms":N*convert(1001,START,DEST),"end_tick":N*1001,
            "end_rounded_ms":starts[-1],"boundary_sum_ms":sum(b-a for a,b in zip(starts,starts[1:])),
            "boundaries_ms":starts}


def model(convert,full):
    signed={str(n):[convert(n,START,DEST,c) for c in NATIVE_MODES]
            for n in (-15,15,-45,45)}
    ticks=(14,15,16)
    bins=[convert(k,START,DEST) for k in ticks]
    sentinels=[convert(k,START,DEST,5|PASS_MINMAX) for k in (I64MIN,I64MAX)]
    cases=0
    if full:
        for a in BASES:
            for b in BASES:
                for v in range(-90,91):
                    val=v*Fraction(*a)/Fraction(*b)
                    for mode in NATIVE_MODES:
                        native(convert(v,a,b,mode)==reference(val,mode),"NATIVE_ORACLE")
                        cases+=1
    return {"signed":signed,"collision":{"source_ticks":ticks,"target_ticks":bins,
                                         "at_one":[k for k,q in zip(ticks,bins) if q==1]},
            "sentinels":sentinels,"sweep":cases}


def evidence(ffmpeg,ffprobe,convert,work,full):
    make(ffmpeg,work)
    a=inspect(ffprobe,work,"source.mp4","mov","source")
    b=inspect(ffprobe,work,"target.mkv","matroska","target")
    for r in (a,b):
        for j in (0,3,11):
            bind(r,location(r,j))
    return {"source":a,"target":b,"pairs":packet_pairs(convert,a,b),
            "duration":duration(convert),**model(convert,full)}


def negative(d,convert,name):
    if name=="rounded-spans-summed":
        x=d["duration"]
        require(x["sum_each_ms"]==x["end_rounded_ms"],"ENDPOINT_MISMATCH")
    elif name=="truncate-as-nearest":
        require(convert(2002,START,DEST,0)==d["pairs"][2]["to_tick"],"ROUNDING_POLICY")
    elif name=="unknown-as-zero":
        require(convert_time(convert,None,START,DEST)==0,"UNKNOWN_NOT_ZERO")
    elif name=="sentinel-as-number":
        value(I64MIN)
    elif name=="input-rate-as-origin":
        r=d["source"]
        native(Fraction(r["nominal_rate"])==Fraction(30000,1001),"RATE_FIXTURE")
        require(r["original_clock_anchor"] is not None,"ORIGIN_UNPROVED")
    elif name=="two-source-ticks-as-one-identity":
        unique(d["collision"]["at_one"])
    elif name=="position-transplant":
        bind(d["target"],location(d["source"],3))
    elif name=="stale-base":
        d["target"]["base"]="1/30000"
        packet_pairs(convert,d["source"],d["target"])
    elif name=="exact-roundtrip":
        x=d["pairs"][1]
        require(x["roundtrip_ticks"]==x["from_tick"],"ROUNDTRIP_LOSS")
    elif name=="preserve-display-as-file-bytes":
        require(d["source"]["file_sha256"]==d["target"]["file_sha256"],"ARTIFACT_MISMATCH")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--evidence",action="store_true")
    g.add_argument("--reject",choices=NEGATIVES)
    args=p.parse_args()
    ffmpeg,ffprobe=(shutil.which(k) for k in ("ffmpeg","ffprobe"))
    try:
        native(ffmpeg and ffprobe,"TOOL")
        ffmpeg,ffprobe=(str(Path(k).resolve()) for k in (ffmpeg,ffprobe))
        convert=api()
    except (AttributeError,OSError,RuntimeError) as exc:
        p.exit(69,f"NATIVE UNAVAILABLE (not verified): {exc}\n")
    try:
        with tempfile.TemporaryDirectory(prefix="lv044-owned-") as work:
            d=evidence(ffmpeg,ffprobe,convert,Path(work),args.evidence)
            if args.evidence:
                print(json.dumps(d,sort_keys=True,separators=(",",":")))
                return 0
            try:
                negative(d,convert,args.reject)
            except Reject as exc:
                if str(exc)==NEGATIVES[args.reject]:
                    print(f"REJECT {args.reject} {exc}")
                    return 241+tuple(NEGATIVES).index(args.reject)
                raise
            p.exit(1,f"UNEXPECTED ACCEPT {args.reject}\n")
    except (Reject,RuntimeError,OSError,ValueError,KeyError,TypeError,subprocess.TimeoutExpired) as exc:
        p.exit(70,f"EXPERIMENT ERROR {exc}\n")


if __name__=="__main__":
    raise SystemExit(main())
