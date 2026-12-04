"""MB001: synthetic, ordinary-user, standard-library-only evidence replay. No device I/O."""
from dataclasses import dataclass, replace
from math import atan2, cos, hypot, isfinite, pi, sin
from itertools import combinations
import json

@dataclass(frozen=True)
class Row:
    t: int                # sampled milliseconds, shared synthetic monotonic clock
    boot: str
    q: int                # encoder acquisition ID, not publication sequence
    left: int             # unwrapped, forward-positive, wheel-side counts
    right: int
    cmd_v: float          # applied command at listed instants only
    cmd_w: float
    marker_q: int | None  # independent observer's acquisition ID
    x: float | None
    y: float | None
    yaw: float | None

PASS, FAIL, UNKNOWN = "支持", "反证", "未知"
BASELINE = tuple(Row(t, "u1", n, 128, 128, 0., 0., n, 1., 2., 0.) for n,t in enumerate(range(0,501,100)))
def valid(v):
    return v is not None and isfinite(v)
def fresh(seq):
    return all(isinstance(i,int) for i in seq) and all(b>a for a,b in zip(seq,seq[1:]))
def outcome(rows):
    ans = dict(cmd=UNKNOWN,wheel=UNKNOWN,body=UNKNOWN)
    if len(rows)<2 or rows[0].t!=0 or rows[-1].t!=500: return ans
    if any(b.boot!=a.boot or not 0 < b.t-a.t <= 120 for a,b in zip(rows,rows[1:])): return ans
    if all(valid(v) for r in rows for v in (r.cmd_v,r.cmd_w)):
        ans["cmd"] = PASS if all(r.cmd_v==0 and r.cmd_w==0 for r in rows) else FAIL
    if fresh([r.q for r in rows]) and all(isinstance(v,int) for r in rows for v in (r.left,r.right)):
        # whole-window excursion, NOT an upper bound on continuous wheel travel
        excursion=max(max(col)-min(col) for col in ([r.left for r in rows],[r.right for r in rows]))
        ans["wheel"] = PASS if excursion<=1 else FAIL
    if not fresh([r.marker_q for r in rows]) or not all(valid(v) for r in rows for v in (r.x,r.y,r.yaw)):
        return ans
    ds, da = [], []
    for a,b in combinations(rows,2):
        ds.append(hypot(b.x-a.x,b.y-a.y))
        da.append(abs(atan2(sin(b.yaw-a.yaw),cos(b.yaw-a.yaw))))
    # Per-pose bounded radial position error = 1 mm, angular error = 4 mrad.
    # Compare every pair. More samples are not evidence about unsampled instants.
    # eps here only defines deterministic floating-point ties on generated data.
    ep=1e-12
    if max(ds)-.002 > .006+ep or max(da)-.008 > .020+ep: ans["body"]=FAIL
    elif max(ds)+.002 <= .006+ep and max(da)+.008 <= .020+ep: ans["body"]=PASS
    return ans

def edit(**cols):
    return tuple(replace(r, **{k:v(i,r) for k,v in cols.items()}) for i,r in enumerate(BASELINE))
def cases():
    return {
      "静止基准": BASELINE,
      "被推移但轮未转": edit(x=lambda i,r:r.x+i*.004),
      "车身固定但轮转": edit(right=lambda i,r:r.right+2*i),
      "中途偏移后返回": edit(y=lambda i,r:r.y+(.012 if i==2 else 0)),
      "位置灰区": edit(x=lambda i,r:r.x+(.006 if i else 0)),
      "标记冻结": edit(marker_q=lambda i,r:0),
      "轮序号冻结": edit(q=lambda i,r:0),
      "会话重启": edit(boot=lambda i,r:"u2" if i>=3 else "u1"),
      "角度跨分支": edit(yaw=lambda i,r:pi-.001 if i%2==0 else -pi+.001),
      "原地转身": edit(yaw=lambda i,r:i*.013),
      "撤停后又给速度": edit(cmd_v=lambda i,r:.05 if i==3 else 0.),
      "掉样超出间隔": BASELINE[:2]+BASELINE[3:],
    }
if __name__=="__main__":
    print(json.dumps({k:outcome(v) for k,v in cases().items()},ensure_ascii=False,indent=2))
