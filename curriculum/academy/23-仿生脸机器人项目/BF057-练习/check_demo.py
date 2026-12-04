from pathlib import Path
import itertools,json,sys,wave,struct
p=Path(sys.argv[1]) if len(sys.argv)==2 else Path(__file__).with_name("demo")
d=json.loads((p/"report.json").read_text())
E={
"base":([113,117],[6,11],[-1,8],"includes-zero",None),
"queue_only":([113,117],[6,11],[-1,8],"includes-zero",None),
"unknown_audio_delay":([113,117],[6,11],None,"unknown","delay-unverified"),
"unknown_video_delay":([113,117],[6,11],None,"unknown","delay-unverified"),
"wrong_event":([113,117],None,None,"unknown","identity"),
"wrong_clock":([113,117],None,None,"unknown","clock"),
"masked_closed":([109,117],[2,11],[-5,8],"includes-zero",None),
"never_released":(None,None,None,"unknown","release"),
"bad_delay":([113,117],[6,11],None,"unknown","delay-invalid"),
"positive":([113,117],[6,11],[9,17],"later",None),
"negative":([113,117],[6,11],[-12,-3],"earlier",None),
"asset_offset":([113,117],[3,8],[-4,5],"includes-zero",None)}
if set(E)!=set(d["raw"]) or set(E)!=set(d["result"]): raise SystemExit("case identities")
for k,(v,raw,cor,s,why) in E.items():
    a=[109,110] if k=="asset_offset" else [106,107]
    if d["result"][k]!=dict(audio_record=a,visual_record=v,record_difference=raw,corrected=cor,disposition=s,reason=why):
        raise SystemExit("witness: "+k)
    if cor is not None:
        r=d["raw"][k]
        vals=[j-b-i+c for i,j,c,b in itertools.product(*(range(z[0],z[1]+1)
             for z in (a,v,r["audio_delay"],r["video_delay"])))]
        if [min(vals),max(vals)]!=cor: raise SystemExit("enumeration: "+k)
with wave.open(str(p/"marker.wav"),"rb") as f:
    if (f.getnchannels(),f.getsampwidth(),f.getframerate(),f.getnframes())!=(1,2,1000,144):
        raise SystemExit("wav contract")
    sig=struct.unpack("<144h",f.readframes(144))
if [(i,a) for i,a in enumerate(sig) if a]!=[(106,18000)]: raise SystemExit("marker content")
print("PASS BF057: PCM marker and 12 evidence cards, independent extrema")
