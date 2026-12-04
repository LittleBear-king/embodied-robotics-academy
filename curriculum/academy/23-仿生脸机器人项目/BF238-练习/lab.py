from argparse import ArgumentParser
from copy import deepcopy
import csv
from fractions import Fraction as Q
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from struct import pack
import sys
import wave

TAKE="synthetic-take-1"
SLOTS=("p0","p1","p2")
KINDS=("audio","video")
RATE=8000
HEADER=b"YUV4MPEG2 W8 H8 F10:1 Ip A1:1 C420jpeg\n"
FRAME_BYTES=96


def sha(data):
    return sha256(data).hexdigest()


def audio(i):
    tmp=BytesIO()
    with wave.open(tmp,"wb") as f:
        f.setparams((1,2,RATE,0,"NONE","not compressed"))
        values=(1200 if (j//(4+i))%2==0 else -1200 for j in range(1600))
        f.writeframes(b"".join(pack("<h",v) for v in values))
    return tmp.getvalue()


def video(i):
    return HEADER+b"".join(b"FRAME\n"+bytes([32+35*i+12*j])*64+bytes([128])*32 for j in (0,1))


def duration(kind,data):
    if kind=="audio":
        with wave.open(BytesIO(data),"rb") as f:
            if (f.getframerate(),f.getnchannels(),f.getsampwidth())!=(RATE,1,2):
                raise ValueError("audio shape")
            n=f.getnframes()
            if len(f.readframes(n))!=2*n:
                raise ValueError("short PCM")
        return Q(1000*n,RATE)
    if not data.startswith(HEADER):
        raise ValueError("video header")
    d=data[len(HEADER):]
    stride=6+FRAME_BYTES
    if not d or len(d)%stride or any(d[j:j+6]!=b"FRAME\n" for j in range(0,len(d),stride)):
        raise ValueError("video frame shape")
    return 100*(len(d)//stride)


def make():
    files,items={},[]
    for i,key in enumerate(SLOTS):
        for kind,ext,blob,offset in (
            ("audio","wav",audio(i),100),("video","y4m",video(i),1000)):
            path=f"{key}-{kind}.{ext}"
            files[path]=blob
            items.append({"take":TAKE,"slot":key,"kind":kind,"path":path,"sha256":sha(blob),
                          "clock":kind+"-v1","start_ms":200*i+offset,"duration_ms":200})
    return {"schema":"pair-demo-v1","items":items},files


OFFSETS={"audio-v1":100,"video-v1":1000}


def check(manifest,files):
    if manifest.get("schema")!="pair-demo-v1":
        return "wrong-schema", "none", 0
    table={}
    for item in manifest["items"]:
        key=item["slot"],item["kind"]
        k=item["kind"]
        if item["take"]!=TAKE or key[0] not in SLOTS or k not in KINDS:
            return "wrong-identity",":".join(key),0
        if key in table:
            return "duplicate-entry",":".join(key),0
        table[key]=item
    for i,slot in enumerate(SLOTS):
        for k in KINDS:
            tag=slot+":"+k
            if (slot,k) not in table:
                return "missing-entry",tag,0
            x=table[slot,k]
            if x["path"] not in files:
                return "missing-payload",tag,0
            if x["path"]!=f"{slot}-{k}.{('wav' if k=='audio' else 'y4m')}":
                return "wrong-object",tag,0
            data=files[x["path"]]
            if sha(data)!=x["sha256"]:
                return "content-mismatch",tag,0
            if x["clock"]!=k+"-v1":
                return "unknown-clock",tag,0
            if x["start_ms"]-OFFSETS[x["clock"]]!=i*200 or x["duration_ms"]!=200:
                return "wrong-span",tag,0
            try:
                actual=duration(k,data)
            except (ValueError,wave.Error,EOFError):
                return "media-format",tag,0
            if actual!=x["duration_ms"]:
                return "wrong-media-duration",tag,0
    return "all-paired", "none", len(SLOTS)


def inject(m,index,**change):
    m=deepcopy(m)
    m["items"][index].update(change)
    return m


def main():
    p=ArgumentParser()
    options=p.add_mutually_exclusive_group()
    options.add_argument("--new-dir",type=Path)
    options.add_argument("--verify-demo",choices=("complete","deleted-entry"))
    args=p.parse_args()
    if args.verify_demo:
        fixture=Path(__file__).resolve().parent/"demo"
        manifest=json.loads((fixture/f"manifest-{args.verify_demo}.json").read_text(encoding="ascii"))
        blobs={}
        for slot in SLOTS:
            for kind,ext in (("audio","wav"),("video","y4m")):
                key=f"{slot}-{kind}.{ext}"
                item=fixture/key
                if item.is_file() and not item.is_symlink():
                    blobs[key]=item.read_bytes()
        result=check(manifest,blobs)
        csv.writer(sys.stdout,lineterminator="\n").writerows([
            ("case","status","affected_key","usable_pairs"),(args.verify_demo,*result)])
        return 0 if result[0]=="all-paired" else 2
    out=args.new_dir
    good,files=make()
    missing=deepcopy(good)
    del missing["items"][3]
    without={k:v for k,v in files.items() if k!="p1-video.y4m"}
    trunc=video(1)[:len(HEADER)+6+FRAME_BYTES]
    malformed=video(1)[:-1]
    cases=(
      ("complete",good,files,("all-paired","none",3)),
      ("reordered",{**good,"items":good["items"][::-1]},files,("all-paired","none",3)),
      ("deleted-entry",missing,files,("missing-entry","p1:video",0)),
      ("deleted-payload",good,without,("missing-payload","p1:video",0)),
      ("duplicate",{"schema":good["schema"],"items":[*good["items"],good["items"][3]]},files,
       ("duplicate-entry","p1:video",0)),
      ("foreign-take",inject(good,3,take="other"),files,("wrong-identity","p1:video",0)),
      ("wrong-object",inject(good,3,path="p2-video.y4m",sha256=sha(files["p2-video.y4m"])),
       files,("wrong-object","p1:video",0)),
      ("wrong-digest",inject(good,3,sha256="wrong"),files,("content-mismatch","p1:video",0)),
      ("wrong-clock",inject(good,3,clock="video-old"),files,("unknown-clock","p1:video",0)),
      ("wrong-span",inject(good,3,start_ms=1201),files,("wrong-span","p1:video",0)),
      ("truncated-valid",inject(good,3,sha256=sha(trunc)),{**files,"p1-video.y4m":trunc},
       ("wrong-media-duration","p1:video",0)),
      ("malformed-with-digest",inject(good,3,sha256=sha(malformed)),{**files,"p1-video.y4m":malformed},
       ("media-format","p1:video",0)),
    )
    rows=[]
    for name,m,b,expect in cases:
        result=check(m,b)
        if result!=expect:
            raise RuntimeError((name,result,expect))
        rows.append((name,*result))
    header=("case","status","affected_key","usable_pairs")
    if out is not None:
        out.mkdir()
        for k,b in files.items():
            with (out/k).open("xb") as f:
                f.write(b)
        for name,value in (("manifest-complete.json",good),("manifest-deleted-entry.json",missing),
                           ("contract.json",{"take":TAKE,"slots":SLOTS,"kinds":KINDS,
                                             "start_step_ms":200,"duration_ms":200,
                                             "origin_offsets_ms":OFFSETS})):
            with (out/name).open("x",encoding="ascii") as f:
                f.write(json.dumps(value,sort_keys=True,indent=2)+"\n")
        with (out/"checks.csv").open("x",encoding="utf-8",newline="") as f:
            csv.writer(f,lineterminator="\n").writerows([header,*rows])
    csv.writer(sys.stdout,lineterminator="\n").writerows([header,*rows])


if __name__=="__main__":
    sys.exit(main())
