"""Synthetic playback entries. No real state acquisition or actuator output."""
from pathlib import Path
from fractions import Fraction as F
import json,sys
def cards():
    base=dict(start=100,measured_at=98,value=2,first=8,generation="r1",expected="r1",
              axis="local",mode="observed",entry_budget=5,clock="shared")
    mods={
      "far":{},"already":{"value":8,"entry_budget":0},"reverse":{"value":14},
      "age_equal":{"measured_at":97},"stale":{"measured_at":96},
      "stale_but_equal":{"measured_at":96,"value":8},"future":{"measured_at":101},
      "absent":{"value":None},"old_generation":{"generation":"r0"},
      "command_only":{"mode":"command"},"bad_axis":{"axis":"other"},
      "late_start":{"start":102},"clock_unknown":{"clock":"other"},
      "budget_fail":{"entry_budget":4},"short":{"value":7,"entry_budget":1},
      "ancient_receive":{"measured_at":80,"received_at":99},
    }
    return {k:{**base,**v} for k,v in mods.items()}
def compute(r):
    def block(status,c,age=None):
        return dict(status=status,reason=c,age=age,offset=None,entry=None)
    if r["generation"]!=r["expected"] or r["axis"]!="local":
        return block("unknown","identity")
    if r["clock"]!="shared" or r["mode"]!="observed" or r["value"] is None:
        return block("unknown","observation")
    age=r["start"]-r["measured_at"]
    if not 0<=age<=3:
        return block("unknown","age",age)
    q,p=r["value"],r["first"]
    delta=p-q
    # Peak of the zero-tangent cubic is 3/2 * abs(delta) / T.
    ticks=(3*abs(delta)+3)//4
    if ticks>r["entry_budget"]:
        return block("blocked","entry-budget",age)
    vals=[str(q)] if not ticks else [
        str(F(q)+delta*(3*u*u-2*u*u*u)) for u in (F(i,ticks) for i in range(ticks+1))]
    return dict(status="ready",reason=None,age=age,offset=ticks,
                entry=dict(values=vals,first_pose_index=ticks,naive_jump=delta,
                           peak=str(F(3*abs(delta),2*ticks)) if ticks else "0"))

def main():
    raw=cards()
    out=json.dumps(dict(raw=raw,result={k:compute(v) for k,v in raw.items()}),
                   sort_keys=True,indent=2)+"\n"
    if len(sys.argv)==1: print(out,end="")
    elif len(sys.argv)==3 and sys.argv[1]=="--new-dir":
        outdir=Path(sys.argv[2]);outdir.mkdir()
        (outdir/"report.json").write_text(out,encoding="utf-8")
    else: raise SystemExit("usage: lab.py [--new-dir NEW_PATH]")
if __name__=="__main__":main()
