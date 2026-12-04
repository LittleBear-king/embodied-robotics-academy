"""Synthetic simulation/render separation witnesses; no simulator or renderer used."""
from fractions import Fraction as F
import json


def simulate(actions,render_ticks):
    milestones=set(render_ticks)
    if not actions or any(type(n)!=int or not 0<=n<=len(actions) for n in milestones):
        raise ValueError("render ticks need a compatible declared simulation horizon")
    x=F(0)
    physics=[(0,x)]
    frames=[(0,int(x//2))] if 0 in milestones else []
    for i,u in enumerate(actions,1):
        x+=F(u)
        physics.append((i,x))
        if i in milestones:
            frames.append((i,int(x//2)))
    return physics,frames


def legacy_render_driven(actions,frame_events):
    """Intentionally wrong: frame event count advances simulation once each."""
    if len(frame_events)>len(actions):
        raise ValueError("too many frame requests for the signed fixture")
    x=F(0)
    for u in actions[:len(frame_events)]:
        x+=F(u)
    return len(frame_events),x


def choose_frame(frames,episode,tick,available_cutoff,max_age):
    if any(type(v)!=int or v<0 for v in (episode,tick,available_cutoff,max_age)):
        raise ValueError("only nonnegative integral stamps in the shared toy timeline")
    for ep,capture,ready,_ in frames:
        if any(type(v)!=int or v<0 for v in (ep,capture,ready)) or ready<capture:
            raise ValueError("invalid capture / ready stamp")
    viable=[(capture,label) for ep,capture,ready,label in frames
            if ep==episode and tick-max_age<=capture<=tick and ready<=available_cutoff]
    if not viable:
        return None
    latest=max(t for t,_ in viable)
    labels={label for t,label in viable if t==latest}
    if len(labels)!=1:
        raise ValueError("conflicting frames for one selected state tick")
    return latest,next(iter(labels))


def queue_completions(arrivals,service):
    a=tuple(map(F,arrivals))
    service=F(service)
    if service<=0 or any(t<0 for t in a) or any(y<x for x,y in zip(a,a[1:])):
        raise ValueError("need a monotone timeline and positive service")
    result=[]
    last=F(0)
    for t in a:
        last=max(t,last)+service
        result.append(last)
    return result


def physics_wall_marks(n,step_cost,render_cost=0,render_each=0):
    if type(n)!=int or n<1 or step_cost<=0 or render_cost<0 or render_each<0:
        raise ValueError("invalid synthetic serial schedule")
    return [i*F(step_cost)+(i//render_each)*F(render_cost) if render_each else i*F(step_cost)
            for i in range(1,n+1)]


def closed_loop(delay,steps):
    if type(delay)!=int or delay<0 or type(steps)!=int or steps<1:
        raise ValueError("nonnegative image delay and positive step count required")
    states=[0]
    for tick in range(steps):
        # The toy pixel contains the exact synthetic position; reset sample is at tick zero.
        measurement=states[max(0,tick-delay)]
        states.append(states[-1]+(1 if measurement<1 else -1))
    return states


def demo():
    actions=[1]*6
    left=(0,2,2,6)
    right=(1,3,5)
    a,fa=simulate(actions,left)
    b,fb=simulate(actions,right)
    history=[(7,0,1,"old"),(7,3,4,"valid"),(7,4,7,"not_ready"),
             (7,6,6,"future"),(6,5,5,"wrong_episode")]
    read= lambda arr:list(map(str,arr))
    pa=physics_wall_marks(6,2)
    pb=physics_wall_marks(6,2,5,2)
    commit=[2]+[t+2 for t in pb[:-1]]
    return {
        "pure_trace_same":a==b,
        "pure_terminal":read(a[-1]),
        "sampled_frame_ticks":[[n for n,_ in f] for f in (fa,fb)],
        "wrong_callback_terminal":[read(legacy_render_driven(actions,f)) for f in (left,right)],
        "same_pixel_different_status":[[int(F(x)//2),x>4] for x in (4,5)],
        "choose_eligible":choose_frame(history,7,5,6,2),
        "stricter_age_no_frame":choose_frame(history,7,5,6,1),
        "serial_wall_ms":[read(pa),read(pb)],
        "physical_commit_ms_with_blocking_render":read(commit),
        "physical_commits_by_wall_14_with_blocking_render":sum(t<=14 for t in commit),
        "pixel_feedback_fresh_vs_delayed":[closed_loop(k,3) for k in (0,1)],
        "completed_by_wall_14_within_6_step_job":[sum(t<=14 for t in p) for p in (pa,pb)],
        "async_FIFO_finish_each_frame":read(queue_completions((0,1,2,3),F(5,2))),
        "scope":"exact toy arithmetic, no rendering, simulator, devices, media or network",
    }


if __name__=="__main__":
    print(json.dumps(demo(),ensure_ascii=False,sort_keys=True))
