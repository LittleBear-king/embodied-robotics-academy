"""LV041: compare an owned MPEG-2 elementary stream with legal Matroska wraps."""
import argparse
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
import wave

N, W, H = 8, 16, 16
ALIASES = {
    "bare": "coded.blob", "alias": "label-only.mkv",
    "zero": "zero.blob", "shifted": "shifted.blob", "multi": "multi.blob",
}
NEGATIVES = {
    "extension-as-container": "FORMAT_LAYER",
    "bare-as-av-pair": "STREAM_ROLE",
    "guess-as-origin": "ORIGIN_UNPROVED",
    "copied-offset": "LOCATION_SCOPE",
    "rebased-as-original": "ORIGIN_MISMATCH",
    "codec-as-payload-proof": "PAYLOAD_PROOF",
    "duplicate-ordinal": "MATCH_IDENTITY",
    "packet-match-as-file-match": "ARTIFACT_MISMATCH",
    "first-audio-as-visual": "STREAM_ROLE",
    "pos-as-payload": "POSITION_SEMANTICS",
}


class Reject(Exception):
    pass


def require(ok, why):
    if not ok:
        raise Reject(why)


def native(ok, why):
    if not ok:
        raise RuntimeError(why)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def run(exe, args, work):
    d = subprocess.run([exe,*args],cwd=work,stdin=subprocess.DEVNULL,capture_output=True,
                       timeout=10,env=dict(os.environ,LC_ALL="C"),check=False)
    native(d.returncode==0 and not d.stderr.strip(),
           f"{Path(exe).name} {d.returncode}: {d.stderr.decode(errors='replace').strip()}")
    return d.stdout


def build_source(ffmpeg,work):
    frames=b"".join(bytes((32+i*19,))*(W*H)+bytes((128,))*(W*H//2) for i in range(N))
    (work/"own.raw").write_bytes(frames)
    run(ffmpeg,["-nostdin","-v","error","-protocol_whitelist","file",
                "-f","rawvideo","-pixel_format","yuv420p","-video_size","16x16",
                "-framerate","25","-i","own.raw","-map","0:v:0","-c:v","mpeg2video",
                "-bf","0","-g","8","-threads:v","1","-flags:v","+bitexact",
                "-f","mpeg2video","coded.blob"],work)
    (work/ALIASES["alias"]).write_bytes((work/"coded.blob").read_bytes())
    audio=tuple((k%19-9)*30 for k in range(5120))
    payload=struct.pack(f"<{len(audio)}h",*audio)
    with wave.open(str(work/"own.wav"),"wb") as w:
        w.setparams((1,2,16000,0,"NONE","not compressed"))
        w.writeframes(payload)
    return sha(payload)


def wrap(ffmpeg,work,out,origin,audio):
    args=["-nostdin","-v","error","-protocol_whitelist","file",
          "-f","mpegvideo","-i","coded.blob"]
    if audio:
        args+=["-protocol_whitelist","file","-f","wav","-i","own.wav"]
    args+=["-map","0:v:0"]
    if audio:
        args+=["-map","1:a:0"]
    args+=["-c","copy","-bsf:v",f"setts=pts=N*40+{origin}:dts=N*40+{origin}:"
          "duration=40:time_base=1/1000","-fflags","+bitexact","-f","matroska",out]
    run(ffmpeg,args,work)


def stamp(row, base, key):
    t=row.get(key)
    if t is None:
        return None
    ms=Fraction(int(t))*Fraction(base)*1000
    native(ms.denominator==1,"TIMESTAMP_GRID")
    return int(ms)


def inspect(ffprobe,work,key,origin):
    artifact=ALIASES[key]
    data=(work/artifact).read_bytes()
    native(0<len(data)<65536,"FILE_SIZE")
    parsed=json.loads(run(ffprobe,["-v","error","-protocol_whitelist","file",
          "-format_whitelist","mpegvideo,matroska","-show_format","-show_streams",
          "-show_packets","-show_data_hash","sha256",
          "-show_entries","format=format_name,start_time:stream=index,codec_name,codec_type,"
          "time_base,width,height,sample_rate,channels:packet=stream_index,pos,pts,dts,duration,"
          "size,data_hash","-of","json","-i",artifact],work))
    name=parsed["format"]["format_name"]
    native(name in ("mpegvideo","matroska,webm"),"FORMAT_WITNESS")
    kind="elementary" if name=="mpegvideo" else "container"
    streams=[]
    for s in parsed["streams"]:
        streams.append({"index":s["index"],"role":s["codec_type"],"codec":s["codec_name"],
                        "time_base":s["time_base"],"width":s.get("width"),
                        "height":s.get("height"),
                        "sample_rate":int(s["sample_rate"]) if "sample_rate" in s else None,
                        "channels":s.get("channels")})
    by_id={s["index"]:s for s in streams}
    videos, audio=[] , []
    for p in parsed["packets"]:
        stream=by_id[p["stream_index"]]
        q, pos, h = int(p["size"]),int(p["pos"]),p["data_hash"].removeprefix("SHA256:")
        native(q>0 and 0<=pos<len(data) and re.fullmatch("[a-f0-9]{64}",h),"PACKET_BOUNDS")
        packet={"stream":stream["index"],"pos":pos,"size":q,"sha":h,
                "pts_ms":stamp(p,stream["time_base"],"pts"),
                "dts_ms":stamp(p,stream["time_base"],"dts"),
                "duration_ms":stamp(p,stream["time_base"],"duration"),
                "window_matches_packet": pos+q<=len(data) and sha(data[pos:pos+q])==h}
        (videos if stream["role"]=="video" else audio).append(packet)
    for j,x in enumerate(videos):
        x["ordinal"]=j
    return {"format":name,"kind":kind,"filename":artifact,"artifact_bytes":len(data),
            "artifact_sha256":sha(data),"scope":key,"streams":streams,"video":videos,
            "audio":audio,"audio_bytes":sum(x["size"] for x in audio),
            "declared_origin_ms":origin,
            "reported_start":parsed["format"].get("start_time"),
            "bare_packet_file_bytes_match":all(x["window_matches_packet"] for x in videos)
            if kind=="elementary" else None}


def role(report,wanted,index=None):
    matches=[s for s in report["streams"] if s["role"]==wanted
             and (index is None or s["index"]==index)]
    require(len(matches)==1,"STREAM_ROLE")
    return matches[0]


def matches_payload(a,b):
    for r in (a,b):
        require([x["ordinal"] for x in r["video"]]==list(range(N)),"MATCH_IDENTITY")
        require(all(re.fullmatch("[a-f0-9]{64}",x["sha"]) for x in r["video"]),"PAYLOAD_PROOF")
    require([(x["size"],x["sha"]) for x in a["video"]]==
            [(x["size"],x["sha"]) for x in b["video"]],"PAYLOAD_PROOF")


def time_origin(report,want):
    actual=report["declared_origin_ms"]
    require(actual is not None,"ORIGIN_UNPROVED")
    require(actual==want and [x["pts_ms"] for x in report["video"]]==
            [want+40*i for i in range(N)],"ORIGIN_MISMATCH")


def locator(report,i):
    x=report["video"][i]
    return {"scope":report["scope"],"artifact_sha256":report["artifact_sha256"],
            "ordinal":i,"pos":x["pos"],"size":x["size"],"sha":x["sha"]}


def bind_location(report,ticket,as_raw_payload=False):
    require(ticket["scope"]==report["scope"] and
            ticket["artifact_sha256"]==report["artifact_sha256"],"LOCATION_SCOPE")
    x=report["video"][ticket["ordinal"]]
    require(all(ticket[k]==x[k] for k in ("pos","size","sha")),"LOCATION_SCOPE")
    if as_raw_payload:
        require(x["window_matches_packet"],"POSITION_SEMANTICS")
    return x


def evidence(ffmpeg,ffprobe,work):
    audio_sha=build_source(ffmpeg,work)
    for key,when in (("zero",0),("shifted",200),("multi",0)):
        wrap(ffmpeg,work,ALIASES[key],when,key=="multi")
    data={k:inspect(ffprobe,work,k,None if k in ("bare","alias") else 200 if k=="shifted" else 0)
          for k in ALIASES}
    a=data["bare"]
    for key,r in data.items():
        role(r,"video")
        matches_payload(a,r)
        if key in ("zero","shifted","multi"):
            time_origin(r, 200 if key=="shifted" else 0)
            name=f"take-{key}.bin"
            run(ffmpeg,["-nostdin","-v","error","-protocol_whitelist","file",
                        "-f","matroska","-i",ALIASES[key],"-map","0:v:0","-c","copy",
                        "-f","mpeg2video",name],work)
            r["extracted_sha256"]=sha((work/name).read_bytes())
    m=data["multi"]
    role(m,"audio")
    recovered=run(ffmpeg,["-nostdin","-v","error","-protocol_whitelist","file",
                  "-f","matroska","-i",ALIASES["multi"],"-map","0:a:0","-c:a","pcm_s16le",
                  "-f","s16le","pipe:1"],work)
    m["audio_source_sha256"],m["audio_recovered_sha256"]=audio_sha,sha(recovered)
    z=data["zero"]
    result=[]
    for i in (0,3,7):
        x=bind_location(a,locator(a,i),as_raw_payload=True)
        y=bind_location(z,locator(z,i))
        result.append({"ordinal":i,"bare_pos":x["pos"],"container_pos":y["pos"],
                       "video_bytes":x["size"],"same_payload":(x["size"],x["sha"])==
                       (y["size"],y["sha"])})
    data["placement"]=result
    return data


def negative(d,name):
    a,z,b,m=(d[k] for k in ("bare","zero","shifted","multi"))
    if name=="extension-as-container":
        require(d["alias"]["kind"]=="container","FORMAT_LAYER")
    elif name=="bare-as-av-pair":
        role(a,"audio")
    elif name=="guess-as-origin":
        time_origin(a,0)
    elif name=="copied-offset":
        bind_location(z,locator(a,3))
    elif name=="rebased-as-original":
        time_origin(b,0)
    elif name=="codec-as-payload-proof":
        z["video"][0]["sha"]=""
        matches_payload(a,z)
    elif name=="duplicate-ordinal":
        z["video"][-1]["ordinal"]=z["video"][-2]["ordinal"]
        matches_payload(a,z)
    elif name=="packet-match-as-file-match":
        matches_payload(a,z)
        require(a["artifact_sha256"]==z["artifact_sha256"],"ARTIFACT_MISMATCH")
    elif name=="first-audio-as-visual":
        index=role(m,"audio")["index"]
        role(m,"video",index=index)
    elif name=="pos-as-payload":
        bind_location(z,locator(z,0),as_raw_payload=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--evidence",action="store_true")
    g.add_argument("--reject",choices=NEGATIVES)
    args=p.parse_args()
    ffmpeg,ffprobe=(shutil.which(n) for n in ("ffmpeg","ffprobe"))
    if not ffmpeg or not ffprobe:
        p.exit(69,"NATIVE UNAVAILABLE (not verified): need ffmpeg and ffprobe\n")
    ffmpeg,ffprobe=(str(Path(n).resolve()) for n in (ffmpeg,ffprobe))
    try:
        with tempfile.TemporaryDirectory(prefix="lv041-owned-") as d:
            data=evidence(ffmpeg,ffprobe,Path(d))
            if args.evidence:
                print(json.dumps(data,sort_keys=True,separators=(",",":")))
                return 0
            try:
                negative(data,args.reject)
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
