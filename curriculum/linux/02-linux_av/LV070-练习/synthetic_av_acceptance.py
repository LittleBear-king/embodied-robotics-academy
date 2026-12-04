"""Self-contained, purely symbolic synchronization and quality capstone."""
import argparse
from collections import Counter
from dataclasses import dataclass, replace
from fractions import Fraction
from hashlib import sha256
from itertools import product
import json
import sys


class Invalid(ValueError):
    pass


def need(ok, reason):
    if not ok:
        raise Invalid(reason)


def canon(v):
    return json.dumps(v,sort_keys=True,separators=(",",":"))


def digest(v):
    return sha256(canon(v).encode("ascii")).hexdigest()


def numeric(values):
    return None if values is None else [str(x) for x in values]


def archive():
    n,head,end = 51*960,312,48312
    m = 9912
    return {"codec_label":"ogg-opus-paper-example","origin":0,"decoded":n,"head":head,
            "end":end,"tail":n-end,"emitted":end-head,"marker":m,"presented_marker":m-head,
            "marker_ms":str(apos(m))}


def apos(raw):
    need(312<=raw<48312,"archive_coordinate_invalid")
    return Fraction(raw-312,48)


def diff(audio,visual):
    return audio[0]-visual[1],audio[1]-visual[0]


def verdict(pair):
    lo,hi = pair
    if -10<=lo<=hi<=10:
        return "pass"
    if lo>10 or hi< -10:
        return "fail"
    return "mixed"


def double_trim():
    m = archive()["presented_marker"]-312
    t = Fraction(m,48)
    e = diff((t,t),(199,201))
    return {"emitted":archive()["emitted"]-312,"presented_marker":m,"marker_ms":str(t),
            "apparent_sync_ms":numeric(e),"apparent_gate":verdict(e)}


FIT = ((7000,0),(1008000,1000))
HOLDOUT = (507500,500)
PATH_WITNESS = (509502,500)


def affine(anchors):
    (x0,y0),(x1,y1) = anchors
    a = Fraction(y1-y0,x1-x0)
    b = y0-a*x0
    return a,b


def map_video(value,ab):
    a,b = ab
    return a*value+b


def clock():
    ab = affine(FIT)
    x,y = HOLDOUT
    e = map_video(x,ab)-y
    nominal_ab = Fraction(1,1000),Fraction(-7)
    nominal = map_video(x,nominal_ab)-y
    q,t = PATH_WITNESS
    return {"slope":str(ab[0]),"offset":str(ab[1]),
            "fit_error_ms":numeric([map_video(q,ab)-t for q,t in FIT]),
            "holdout":HOLDOUT,"holdout_residual_ms":str(e),"nominal_holdout_residual_ms":str(nominal),
            "path_witness":PATH_WITNESS,"declared_path_step_ms":"2",
            "raw_step_ms":str(map_video(q,nominal_ab)-t),
            "corrected_step_ms":str(map_video(q,ab)-t)}


def phase_count(points,step):
    return (points-1)//step+1


def resample():
    s = Fraction(51,50)
    count=phase_count(103,s)
    return {"source_points":103,"step":str(s),"output_points":count,"split_output":50,
            "carried_phase":str(50*s),"reset_phase":"0","last_phase":str((count-1)*s)}


FRAMES = (("F0",0,300),("F1",300,400),("F2",400,460),("F3",460,700),("F4",700,1000))
WINDOWS = {"startup":(0,300),"steady":(300,700),"tail":(700,1000)}


def scheduled(t):
    return next((name for name,a,b in FRAMES if a<=t<b),None)


def window(t):
    return next((k for k,(a,b) in WINDOWS.items() if a<=t<b),None)


@dataclass(frozen=True)
class Plan:
    id: str
    media: int
    deadline: int | None
    roi: bool = False
    expected: str = "marker"


@dataclass(frozen=True)
class Receipt:
    id: str
    seen: int
    frame: str
    source: str
    raw_audio: int | None
    visual: tuple | None
    image: str = "clear"
    generation: int = 7
    endpoint: str = "same-transition-witness"


PLAN = (Plan("S0",200,60),Plan("S1",240,70,True),Plan("M0",400,92),
        Plan("M1",450,100),Plan("M2",500,None,False,"approved-silent"),
        Plan("M3",550,120),Plan("M4",600,130,True),Plan("T0",700,145),Plan("T1",950,150))


def vt(a,b):
    # Fixture calibration generator, not a host/video clock.
    return (7000+1001*a,7000+1001*b)


RAW = (
    Receipt("S0",50,"F0","source",9912,vt(199,201)),
    Receipt("S1",62,"F0","source",11832,vt(222,224),"away"),
    Receipt("M0",90,"F2","source",19512,vt(399,401)),
    Receipt("M1",99,"F2","source",21912,vt(438,442)),
    Receipt("M2",108,"F3","source-zero",None,vt(499,501)),
    Receipt("M3",114,"F3","concealed-zero",None,vt(549,551)),
    Receipt("M4",128,"F3","source",29112,vt(598,600),"rim"),
    Receipt("T0",155,"F4","source",33912,vt(700,702)),
    Receipt("T1",135,"F4","source",45912,None),
)
BY_ID = {r.id:r for r in RAW}


def clean():
    good = {"S1":replace(BY_ID["S1"],visual=vt(239,241)),
            "M1":replace(BY_ID["M1"],visual=vt(449,451)),
            "M3":replace(BY_ID["M3"],source="source",raw_audio=26712),
            "M4":replace(BY_ID["M4"],image="clear"),
            "T0":replace(BY_ID["T0"],seen=145),
            "T1":replace(BY_ID["T1"],visual=vt(949,951),seen=150)}
    return tuple(good.get(r.id,r) for r in RAW)


EDITS = {"clear":(),"away":((0,8),(6,-8)),"rim":((2,-8),(3,8))}
ROI = (2,3)


def space(image,roi=ROI):
    ref=(32,32,32,224,224,224,224,224)
    cand=list(ref)
    for i,d in EDITS[image]:
        cand[i]+=d
    q=[(a-b)**2 for a,b in zip(ref,cand)]
    edge=Fraction(sum(q[x] for x in roi),len(roi))
    return {"all_mse":str(Fraction(sum(q),8)),"edge_mse":str(edge),"gate":"pass" if edge<=25 else "fail",
            "n":8,"edge_n":len(roi)}


def row(p,r,h):
    f=scheduled(p.media)
    result={"id":p.id,"generation":7,"window":window(p.media),"scheduled_frame":f,
            "plan_ms":p.media,"deadline":p.deadline,"seen":None,"source":None,
            "raw_audio_position":None,"raw_video_ticks":None,"endpoint":None,
            "audio_ms":None,"video_ms":None,"error_ms":None,"receipt":"none","space":None}
    if r is not None and r.seen<=h:
        need(r.id==p.id and r.generation==7,"pair_identity_mismatch")
        need(r.endpoint=="same-transition-witness","endpoint_contract_mismatch")
        need(r.frame==f,"frame_contract_mismatch")
        need(r.source=="source" or r.raw_audio is None,"source_lineage_mismatch")
        result.update(seen=r.seen,source=r.source,endpoint=r.endpoint,
                      raw_audio_position=r.raw_audio,raw_video_ticks=r.visual,
                      space=space(r.image) if p.roi else None)
        ab=affine(FIT)
        video=None if r.visual is None else tuple(map_video(v,ab) for v in r.visual)
        audio=None if r.raw_audio is None else apos(r.raw_audio)
        result.update(audio_ms=None if audio is None else str(audio),video_ms=numeric(video))
        if p.expected=="approved-silent":
            need(r.source=="source-zero","source_lineage_mismatch")
            return dict(result,sync="excluded",reason="source_zero_no_marker_contract")
        if audio is not None and video is not None:
            need(video[0]<=video[1],"invalid_visual_witness")
            e=diff((audio,audio),video)
            return dict(result,error_ms=numeric(e),sync=verdict(e),reason="same_identity_witness",
                        receipt="timely" if r.seen<=p.deadline else "late")
        reason="local_concealment_not_source" if r.source=="concealed-zero" else "missing_visual_anchor"
    else:
        reason="receipt_not_visible"
    need(p.expected=="marker","exemption_evidence_missing")
    return dict(result,sync="pending" if h<p.deadline else "unknown",reason=reason)


def subtotal(rows):
    s=Counter(r["sync"] for r in rows)
    a=Counter(r["receipt"] for r in rows)
    c=len(rows)
    k=s["pass"]+s["fail"]+s["mixed"]
    need(c==k+s["unknown"]+s["pending"]+s["excluded"] and k==a["timely"]+a["late"],"ledger_internal")
    return {"planned":c,"eligible":c-s["excluded"],"excluded":s["excluded"],
            "known":k,"unknown":s["unknown"],"pending":s["pending"],"timely":a["timely"],"late":a["late"],
            "pass":s["pass"],"fail":s["fail"],"mixed":s["mixed"]}


def abs_pair(e):
    a,b=e
    return (0 if a<=0<=b else min(abs(a),abs(b)),max(abs(a),abs(b)))


def avg_intervals(part):
    return None if not part else numeric([Fraction(sum(p[i] for p in part),len(part)) for i in (0,1)])


def evaluate(receipts,h):
    indexed={r.id:r for r in receipts}
    need(len(indexed)==len(receipts) and set(indexed)<=set(p.id for p in PLAN),"pair_identity_mismatch")
    rows=[row(p,indexed.get(p.id),h) for p in PLAN]
    m=subtotal(rows)
    e=[tuple(map(Fraction,r["error_ms"])) for r in rows if r["error_ms"] is not None]
    gates={"failed_sync":m["fail"],"mixed_sync":m["mixed"],"missing_sync":m["unknown"],
           "pending_sync":m["pending"],"late_receipt":m["late"],
           "edge_fail":sum(r["space"] is not None and r["space"]["gate"]=="fail" for r in rows),
           "edge_unmeasured":sum(p.roi and r["space"] is None for p,r in zip(PLAN,rows))}
    reasons=sorted(k for k,v in gates.items() if v)
    return {**m,"horizon":h,"rows":rows,"rows_sha256":digest(rows),
            "windows":{w:subtotal([r for r in rows if r["window"]==w]) for w in WINDOWS},
            "mean_signed_ms":avg_intervals(e),"mean_abs_ms":avg_intervals([abs_pair(x) for x in e]),
            "release":"blocked" if reasons else "pass","reasons":reasons}


BLIND = (("Q0",1,"one"),("Q1",2,"two"),("Q2",1,"one"),("Q3",2,"one"),("Q4",2,"unjudgable"),("Q5",1,None))
PANEL_RAW = tuple((u,v) for u,_,v in BLIND if v is not None)


def unblind(raw,sealed):
    need(sealed is not None,"panel_not_sealed")
    need(digest(raw)==sealed,"panel_commitment_mismatch")
    choices=dict(raw)
    tally=Counter()
    for trial,pos,_ in BLIND:
        val=choices.get(trial,"missing")
        if val in ("one","two"):
            val="candidate" if ("one","two")[pos-1]==val else "reference"
        tally[val]+=1
    return dict(tally)


def grid():
    f=0
    t=0
    r=0
    expected=["F0"]*300+["F1"]*100+["F2"]*60+["F3"]*240+["F4"]*300+[None]
    for i,want in enumerate(expected):
        need(scheduled(i)==want,"frame_oracle")
        f+=1
    for a in range(-12,13):
        for b in range(a,13):
            flags={-10<=k<=10 for k in range(a,b+1)}
            want="mixed" if len(flags)==2 else "pass" if True in flags else "fail"
            need(verdict((a,b))==want,"decision_oracle")
            t+=1
    for n,d in product(range(1,13),repeat=2):
        count=sum(i*n<=102*d for i in range(1225))
        need(count==phase_count(103,Fraction(n,d)),"phase_oracle")
        r+=1
    return {"frame_points":f,"decision_intervals":t,"rate_pairs":r}


def equal_summary_world():
    # Move exactly the same derived timing failures between two startup identities.
    updates = {"S0":vt(182,184),"S1":vt(239,241)}
    second = tuple(replace(r,visual=updates[r.id]) if r.id in updates else r for r in RAW)
    a,b = evaluate(RAW,160),evaluate(second,160)
    by_window_b,by_window_a = b["windows"],a["windows"]
    return {"same_window_subtotals":by_window_a==by_window_b,
            "same_both_means":all(a[k]==b[k] for k in ("mean_signed_ms","mean_abs_ms")),
            "same_release_reasons":a["reasons"]==b["reasons"],
            "failed_ids":[[r["id"] for r in e["rows"] if r["sync"]=="fail"] for e in (a,b)],
            "rows_sha256":[e["rows_sha256"] for e in (a,b)]}


def evidence():
    return {"archive":archive(),"double_trim":double_trim(),"clock":clock(),"resample":resample(),
            "runs":{"140":evaluate(RAW,140),"160":evaluate(RAW,160),"clean":evaluate(clean(),160)},
            "panel":{"raw":PANEL_RAW,"sealed":digest(PANEL_RAW),"tally":unblind(PANEL_RAW,digest(PANEL_RAW)),
                     "sync_excluded_from_votes":True,"sampled_diagnostic_units":["S1","M4","M3"]},
            "grids":grid(),"equal_summary":equal_summary_world()}


REJECTIONS = {
    "equal-rollup":(239,"row_identity_mismatch"),
    "double-trim":(241,"archive_contract_mismatch"),"ignore-eos":(242,"archive_contract_mismatch"),
    "nominal-clock":(243,"clock_holdout_mismatch"),"reset-phase":(244,"phase_carry_mismatch"),
    "closed-frame":(245,"frame_contract_mismatch"),"concealed-marker":(246,"source_lineage_mismatch"),
    "wrong-generation":(247,"pair_identity_mismatch"),"rewrite-frozen":(248,"receipt_cutoff_mismatch"),
    "replace-endpoint":(249,"endpoint_contract_mismatch"),"reverse-sign":(250,"sync_sign_mismatch"),
    "average-only":(251,"independent_gate_mismatch"),"edge-mask-swap":(252,"space_contract_mismatch"),
    "reveal-before-seal":(253,"panel_not_sealed"),"vote-overrides-sync":(254,"independent_gate_mismatch"),
}


def reject(name):
    if name=="equal-rollup":
        q=equal_summary_world()
        need(q["same_window_subtotals"] and q["same_both_means"] and
             q["same_release_reasons"],"counterexample_internal")
        need(q["failed_ids"][0]==q["failed_ids"][1],"row_identity_mismatch")
    elif name=="double-trim":
        need(double_trim()["emitted"]==archive()["emitted"],"archive_contract_mismatch")
    elif name=="ignore-eos":
        a=archive()
        need(a["decoded"]-a["head"]==a["emitted"],"archive_contract_mismatch")
    elif name=="nominal-clock":
        a=clock()
        need(a["nominal_holdout_residual_ms"]==a["holdout_residual_ms"],"clock_holdout_mismatch")
    elif name=="reset-phase":
        a=resample()
        need(a["reset_phase"]==a["carried_phase"],"phase_carry_mismatch")
    elif name=="closed-frame":
        row(PLAN[2],replace(BY_ID["M0"],frame="F1"),160)
    elif name=="concealed-marker":
        row(PLAN[5],replace(BY_ID["M3"],raw_audio=26712),160)
    elif name=="wrong-generation":
        row(PLAN[-1],replace(BY_ID["T1"],generation=8,visual=vt(949,951)),160)
    elif name=="rewrite-frozen":
        need(row(PLAN[-2],BY_ID["T0"],160)["receipt"]=="timely","receipt_cutoff_mismatch")
    elif name=="replace-endpoint":
        row(PLAN[1],replace(BY_ID["S1"],endpoint="queue-arrival"),160)
    elif name=="reverse-sign":
        e=row(PLAN[1],BY_ID["S1"],160)["error_ms"]
        need(numeric(diff((222,224),(240,240)))==e,"sync_sign_mismatch")
    elif name=="average-only":
        q=evaluate(RAW,160)
        need(verdict(tuple(map(Fraction,q["mean_signed_ms"])))!="pass" or q["release"]=="pass",
             "independent_gate_mismatch")
    elif name=="edge-mask-swap":
        need(space("rim",(0,1))==space("rim"),"space_contract_mismatch")
    elif name=="reveal-before-seal":
        unblind(PANEL_RAW,None)
    else:
        need(unblind(PANEL_RAW,digest(PANEL_RAW))["candidate"]==0 or
             row(PLAN[1],BY_ID["S1"],160)["sync"]=="pass","independent_gate_mismatch")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--evidence",action="store_true")
    g.add_argument("--reject",choices=REJECTIONS)
    args=p.parse_args()
    try:
        if args.evidence:
            print(canon(evidence()))
            return 0
        reject(args.reject)
    except Invalid as exc:
        if args.reject:
            code,why=REJECTIONS[args.reject]
            if str(exc)==why:
                print(f"{args.reject}: {exc}",file=sys.stderr)
                return code
        print(f"UNVERIFIED: {exc}",file=sys.stderr)
        return 70
    print("UNVERIFIED: bad claim was not rejected",file=sys.stderr)
    return 70


if __name__=="__main__":
    sys.exit(main())
