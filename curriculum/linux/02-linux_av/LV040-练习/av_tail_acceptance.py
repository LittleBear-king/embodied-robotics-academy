"""LV040: owned 16x16 YUV and S16 arrays, native resample plus local mux/readback."""
import argparse
from contextlib import contextmanager
from copy import deepcopy
import ctypes as C
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

N = 12
W = H = 16
FRAME_BYTES = 384
IN_RATE, OUT_RATE = 48000, 16000
IN_SLOT, OUT_SLOT = 1920, 640
NEGATIVES = {
    "packet-as-picture": "PICTURE_PROOF",
    "audio-bytes-as-frames": "AUDIO_UNIT",
    "media-range-shift": "VIDEO_TIME",
    "consumer-wrong-generation": "SCOPE",
    "declared-close-as-proof": "CLOSE_UNOBSERVED",
    "audio-drained-by-close": "SWR_NOT_DRAINED",
    "container-as-consumer": "CONSUMER_COUNT",
    "repeated-marker-as-normal": "SOURCE_VIDEO_MARKER+VIDEO_MARKER",
    "aligned-short-as-complete": "SOURCE_RANGE+VIDEO_COUNT+AUDIO_COUNT+CONSUMER_COUNT",
    "overlapping-window": "AUDIO_WINDOW",
    "bytes-without-provenance": "AUDIO_CONTENT",
    "duplicate-packet-slot": "PACKET_TIME",
}


class Invalid(Exception):
    pass


def require(ok, reason):
    if not ok:
        raise Invalid(reason)


def native(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def fn(lib, sym, ret, *args):
    f = getattr(lib, sym)
    f.restype, f.argtypes = ret, args
    return f


class SWR:
    def __init__(self):
        sw, av = [C.CDLL(n) for n in ("libswresample.so.4", "libavutil.so.58")]
        p, pp, i, s = C.c_void_p, C.POINTER(C.c_void_p), C.c_int, C.c_char_p
        self.versions = [fn(l,k,C.c_uint)() for l,k in
                         ((sw,"swresample_version"),(av,"avutil_version"))]
        native([v>>16 for v in self.versions]==[4,58],"SWR_ABI")
        self.alloc = fn(sw,"swr_alloc",p)
        self.init = fn(sw,"swr_init",i,p)
        self.free = fn(sw,"swr_free",None,pp)
        self.bound = fn(sw,"swr_get_out_samples",i,p,i)
        self.convert = fn(sw,"swr_convert",i,p,pp,i,pp,i)
        self.set = fn(av,"av_opt_set",i,p,s,s,i)

    @contextmanager
    def context(self):
        ctx = C.c_void_p(self.alloc())
        native(ctx.value,"SWR_ALLOC")
        try:
            for k,v in ((b"in_chlayout",b"mono"),(b"out_chlayout",b"mono"),
                        (b"in_sample_rate",b"48000"),(b"out_sample_rate",b"16000"),
                        (b"in_sample_fmt",b"s16"),(b"out_sample_fmt",b"s16")):
                native(self.set(ctx,k,v,0)==0,f"OPTION {k}")
            native(self.init(ctx)==0,"SWR_INIT")
            yield ctx
        finally:
            self.free(C.byref(ctx))
            native(not ctx.value,"SWR_FREE")

    def fold(self, input_frames, *, omit_tail):
        native(0<len(input_frames)<=N*IN_SLOT,"AUDIO_FIXTURE")
        output = []
        drains = []
        with self.context() as ctx:
            def call(samples):
                count = 0 if samples is None else len(samples)
                upper = self.bound(ctx,count)
                native(0<=upper<=32768,"SWR_BOUND")
                capacity = max(1,upper)
                dest = (C.c_int16*capacity)()
                outs = (C.c_void_p*1)(C.addressof(dest))
                ins = None
                if samples is not None:
                    src = (C.c_int16*count)(*samples)
                    ins = (C.c_void_p*1)(C.addressof(src))
                got = self.convert(ctx,outs,capacity,ins,count)
                native(0<=got<=capacity,"SWR_CONVERT")
                output.extend(dest[:got])
                return got
            feed = call(input_frames)
            if not omit_tail:
                for _ in range(8):
                    drains.append(call(None))
                    if drains[-1]==0:
                        break
                native(drains[-1]==0,"SWR_TAIL_LIMIT")
        return struct.pack(f"<{len(output)}h",*output), {"feed":feed,"drain":drains,
                                                       "output":len(output)}


def image(i):
    return bytes((32+14*i,))*(W*H) + bytes((128,))*(W*H//2)


def aa(i):
    return (200*(i+1),)*IN_SLOT


def sha(block):
    return hashlib.sha256(block).hexdigest()


def invoke(exe, args, directory):
    r = subprocess.run([exe,*args],cwd=directory,stdin=subprocess.DEVNULL,
                       capture_output=True,env=dict(os.environ,LC_ALL="C"),
                       timeout=10,check=False)
    native(r.returncode==0 and not r.stderr.strip(),
           f"{Path(exe).name} {r.returncode}: {r.stderr.decode(errors='replace').strip()}")
    return r.stdout


def encode(ffmpeg,directory):
    invoke(ffmpeg,["-nostdin","-v","error",
                   "-protocol_whitelist","file","-f","rawvideo","-pixel_format","yuv420p",
                   "-video_size","16x16","-framerate","25","-i","own.gray",
                   "-protocol_whitelist","file","-f","s16le","-sample_rate","16000",
                   "-ch_layout","mono","-i","own.pcm","-map","0:v:0","-map","1:a:0",
                   "-c:v","mpeg2video","-threads:v","1","-g","12","-bf","2","-q:v","4",
                   "-flags:v","+bitexact","-c:a","pcm_s16le",
                   "-fflags","+bitexact","-f","matroska","own.mkv"],directory)
    native(0 < (directory/"own.mkv").stat().st_size < 65536,"CONTAINER_SIZE")


def ms(value, base):
    x = Fraction(int(value))*Fraction(base)*1000
    native(x.denominator==1,"MEDIA_POSITION")
    return int(x)


def inventory(ffprobe,directory):
    body = json.loads(invoke(ffprobe,["-v","error","-protocol_whitelist","file",
                 "-format_whitelist","matroska","-show_streams","-show_packets",
                 "-show_entries","stream=index,codec_type,codec_name,sample_rate,channels,time_base"
                 ":packet=stream_index,pts,size","-of","json","-i","own.mkv"],directory))
    video,audio = body["streams"]
    native((video["index"],video["codec_type"],video["codec_name"],
            audio["index"],audio["codec_type"],audio["codec_name"],
            audio["sample_rate"],audio["channels"]) ==
           (0,"video","mpeg2video",1,"audio","pcm_s16le","16000",1),"STREAM_CONTRACT")
    vv, ap = [],[]
    for p in body["packets"]:
        size = int(p["size"])
        native(size>0 and p["stream_index"] in (0,1),"PACKET")
        if p["stream_index"]==0:
            vv.append({"pts_ms":ms(p["pts"],video["time_base"]),"bytes":size})
        else:
            ap.append({"pts_ms":ms(p["pts"],audio["time_base"]),"bytes":size})
    return vv,ap,video["time_base"]


def frame_times(ffprobe,directory,base):
    body=json.loads(invoke(ffprobe,["-v","error","-protocol_whitelist","file",
        "-format_whitelist","matroska","-select_streams","v:0","-show_frames",
        "-show_entries","frame=best_effort_timestamp","-of","json","-i","own.mkv"],directory))
    return [ms(f["best_effort_timestamp"],base) for f in body["frames"]]


def decoded_video(ffmpeg,directory,timestamps,limit=None):
    args=["-nostdin","-v","error","-protocol_whitelist","file","-format_whitelist","matroska",
          "-i","own.mkv","-map","0:v:0","-fps_mode","passthrough","-pix_fmt","yuv420p"]
    if limit is not None:
        args+=["-frames:v",str(limit)]
    raw=invoke(ffmpeg,[*args,"-f","rawvideo","pipe:1"],directory)
    n=len(timestamps) if limit is None else min(limit,len(timestamps))
    native(len(raw)==n*FRAME_BYTES,"DECODED_VIDEO_SIZE")
    rows=[]
    for i,when in enumerate(timestamps[:n]):
        y=raw[i*FRAME_BYTES:i*FRAME_BYTES+W*H]
        level=(sum(y)+len(y)//2)//len(y)
        ident=(level-32+7)//14
        native(0<=ident<N and max(abs(x-(32+14*ident)) for x in y)<=3,"LUMA_MARKER")
        rows.append({"pts_ms":when,"identity":ident,"level":level})
    return rows


def audio_output(ffmpeg,directory):
    raw=invoke(ffmpeg,["-nostdin","-v","error","-protocol_whitelist","file",
                       "-format_whitelist","matroska","-i","own.mkv","-map","0:a:0",
                       "-c:a","pcm_s16le","-f","s16le","pipe:1"],directory)
    native(0<len(raw)<=N*OUT_SLOT*2 and len(raw)%2==0,"AUDIO_READBACK_BYTES")
    return raw


def make_report(ffmpeg,ffprobe,swr,root,mode):
    out=root/mode
    out.mkdir()
    count=11 if mode=="source_prefix" else N
    identities=list(range(count))
    if mode=="replaced_last":
        identities[-1]=identities[-2]
    src=b"".join(image(i) for i in identities)
    pcm=tuple(y for k in range(count) for y in aa(k))
    audio,resample=swr.fold(pcm,omit_tail=(mode=="no_audio_drain"))
    (out/"own.gray").write_bytes(src)
    (out/"own.pcm").write_bytes(audio)
    encode(ffmpeg,out)
    vpkts,apkts,tb=inventory(ffprobe,out)
    abytes=sum(p["bytes"] for p in apkts)
    ts=frame_times(ffprobe,out,tb)
    avideo=decoded_video(ffmpeg,out,ts)
    alternate=decoded_video(ffmpeg,out,ts,limit=11 if mode=="consumer_prefix" else None)
    rawa=audio_output(ffmpeg,out)
    values=struct.unpack(f"<{len(rawa)//2}h",rawa)
    windows=[]
    for i in range(count):
        a,b=i*OUT_SLOT+128,i*OUT_SLOT+512
        native(b<=len(values),"WINDOW_WITHIN_SOURCE")
        v=values[a:b]
        native(max(v)-min(v)<=2,"STEADY_AUDIO_MARKER")
        windows.append({"slot":i,"start":a,"stop":b,"level":sum(v)//len(v)})
    return {"same_plan":sha(b"".join(image(i) for i in range(N))+
                            struct.pack(f"<{N*IN_SLOT}h",*(x for i in range(N) for x in aa(i)))),
            "scope":mode,"video_scope":mode,"consumer_scope":mode,
            "source_video":identities,"source_audio":len(pcm),"source_video_sha256":sha(src),
            "swr":resample,"swr_versions":swr.versions,"swr_output_sha256":sha(audio),
            "audio_recovered":len(values),"audio_packet_bytes":abytes,"audio_packets":apkts,
            "audio_recovered_sha256":sha(rawa),"audio_windows":windows,
            "video_packets":vpkts,"video":avideo,"consumer":alternate,
            "picture_proof":"decoded-luma+media-time",
            "container_sha256":sha((out/"own.mkv").read_bytes()),
            "process_closed":True,"close_observed":True}


def audit(r):
    require(r["scope"]==r["video_scope"]==r["consumer_scope"],"SCOPE")
    require(r["picture_proof"]=="decoded-luma+media-time","PICTURE_PROOF")
    require(r["audio_recovered"]*2==r["audio_packet_bytes"]==r["swr"]["output"]*2,"AUDIO_UNIT")
    require(r["swr"]["feed"]+sum(r["swr"]["drain"])==r["swr"]["output"],"AUDIO_UNIT")
    require(r["swr_output_sha256"]==r["audio_recovered_sha256"],"AUDIO_CONTENT")
    cursor=0
    for pkt in r["audio_packets"]:
        require(pkt["bytes"]%2==0 and abs(Fraction(cursor,16)-pkt["pts_ms"])<=1,
                "AUDIO_PACKET_TIME")
        cursor+=pkt["bytes"]//2
    require(cursor==r["audio_recovered"] and r["audio_packets"][0]["pts_ms"]==0,"AUDIO_UNIT")
    for seq in (r["video"],r["consumer"]):
        require([p["pts_ms"] for p in seq]==[40*i for i in range(len(seq))],"VIDEO_TIME")
        require(all(0<=p["identity"]<N and abs(p["level"]-(32+14*p["identity"]))<=3
                    for p in seq),"PICTURE_PROOF")
    require(r["consumer"]==r["video"][:len(r["consumer"])],"PICTURE_PROOF")
    require(sorted(p["pts_ms"] for p in r["video_packets"])==
            [p["pts_ms"] for p in r["video"]],"PACKET_TIME")
    for i,w in enumerate(r["audio_windows"]):
        require((w["slot"],w["start"],w["stop"])==(i,640*i+128,640*i+512)
                and w["stop"]<=r["audio_recovered"],"AUDIO_WINDOW")
    require(len(r["audio_windows"])==len(r["source_video"]),"AUDIO_WINDOW")
    if not r["close_observed"]:
        return {"decision":"UNKNOWN","reasons":["CLOSE_UNOBSERVED"]}
    require(r["process_closed"],"CLOSE_CONTRADICTION")
    reasons=[]
    if len(r["source_video"])!=N or r["source_audio"]!=N*IN_SLOT:
        reasons.append("SOURCE_RANGE")
    if r["source_video"]!=list(range(len(r["source_video"]))):
        reasons.append("SOURCE_VIDEO_MARKER")
    if not r["swr"]["drain"] or r["swr"]["drain"][-1]!=0:
        reasons.append("SWR_NOT_DRAINED")
    if len(r["video"])!=N:
        reasons.append("VIDEO_COUNT")
    if [p["identity"] for p in r["video"]]!=list(range(len(r["video"]))):
        reasons.append("VIDEO_MARKER")
    if r["audio_recovered"]!=N*OUT_SLOT:
        reasons.append("AUDIO_COUNT")
    if any(abs(w["level"]-200*(i+1))>2 for i,w in enumerate(r["audio_windows"])):
        reasons.append("AUDIO_MARKER")
    if len(r["consumer"])!=N:
        reasons.append("CONSUMER_COUNT")
    return {"decision":"BLOCK" if reasons else "PASS","reasons":reasons}


def evidence(ffmpeg,ffprobe,swr,d):
    keys=("full","no_audio_drain","consumer_prefix","replaced_last","source_prefix")
    result={k:make_report(ffmpeg,ffprobe,swr,d,k) for k in keys}
    result["missing_close"]=deepcopy(result["full"])
    result["missing_close"]["close_observed"]=False
    for r in result.values():
        r["assessment"]=audit(r)
    return result


def negative(ffmpeg,ffprobe,swr,d,name):
    mode={"audio-drained-by-close":"no_audio_drain","container-as-consumer":"consumer_prefix",
          "repeated-marker-as-normal":"replaced_last","aligned-short-as-complete":"source_prefix"}.get(name,"full")
    r=make_report(ffmpeg,ffprobe,swr,d,mode)
    if name=="packet-as-picture":
        r["picture_proof"]="packet"
    elif name=="audio-bytes-as-frames":
        r["audio_recovered"]*=2
    elif name=="media-range-shift":
        for a in (r["video"],r["video_packets"]):
            for x in a:
                x["pts_ms"]+=40
    elif name=="consumer-wrong-generation":
        r["consumer_scope"]="old"
    elif name=="declared-close-as-proof":
        r["close_observed"]=False
    elif name=="overlapping-window":
        r["audio_windows"][-1]["start"]=r["audio_windows"][-2]["start"]
    elif name=="bytes-without-provenance":
        r["swr_output_sha256"]="0"*64
    elif name=="duplicate-packet-slot":
        r["video_packets"][-1]["pts_ms"]=r["video_packets"][-2]["pts_ms"]
    decision=audit(r)
    if decision["decision"]!="PASS":
        if name=="audio-drained-by-close":
            native(decision["reasons"]==["SWR_NOT_DRAINED","AUDIO_COUNT"],"CLOSURE_FIXTURE")
            raise Invalid("SWR_NOT_DRAINED")
        raise Invalid("+".join(decision["reasons"]))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--evidence",action="store_true")
    g.add_argument("--reject",choices=NEGATIVES)
    args=p.parse_args()
    try:
        ffmpeg,ffprobe=(shutil.which(k) for k in ("ffmpeg","ffprobe"))
        native(ffmpeg and ffprobe,"FFMPEG_TOOLS")
        ffmpeg,ffprobe=(str(Path(k).resolve()) for k in (ffmpeg,ffprobe))
        swr=SWR()
    except (AttributeError,OSError,RuntimeError) as exc:
        p.exit(69,f"NATIVE UNAVAILABLE (not verified): {exc}\n")
    try:
        with tempfile.TemporaryDirectory(prefix="lv040-owned-") as temp:
            d=Path(temp)
            if args.evidence:
                print(json.dumps(evidence(ffmpeg,ffprobe,swr,d),sort_keys=True,
                                 separators=(",",":")))
                return 0
            try:
                negative(ffmpeg,ffprobe,swr,d,args.reject)
            except Invalid as exc:
                if str(exc)==NEGATIVES[args.reject]:
                    print(f"REJECT {args.reject} {exc}")
                    return 241+tuple(NEGATIVES).index(args.reject)
                raise
            p.exit(1,f"UNEXPECTED ACCEPT {args.reject}\n")
    except (Invalid,RuntimeError,OSError,ValueError,KeyError,subprocess.TimeoutExpired) as exc:
        p.exit(70,f"EXPERIMENT ERROR {exc}\n")


if __name__=="__main__":
    raise SystemExit(main())
