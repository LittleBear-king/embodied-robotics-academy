"""Single-server discrete deterministic lab; no traffic generated."""
import json

def trial(mode, horizon, service, parameter):
    if min(horizon,service,parameter)<=0 or mode not in {"open","closed"}:
        raise ValueError("invalid plan")
    jobs=[]; next_free=0
    def submit(t):
        nonlocal next_free
        start=max(t,next_free); next_free=start+service
        jobs.append((t,start,next_free))
    if mode=="open":
        for t in range(0,horizon,parameter): submit(t)
    else:
        for _ in range(parameter): submit(0)
        i=0
        while jobs[i][2]<horizon:
            submit(jobs[i][2]); i+=1
    done=[x for x in jobs if x[2]<horizon]
    waiting=[x for x in jobs if x[1]>=horizon]
    return dict(jobs=jobs,offers=len(jobs),completions=len(done),unfinished=len(jobs)-len(done),
                not_started_before_cut=len(waiting),completed_delays=[b-a for a,_,b in done])

if __name__=="__main__":
    print(json.dumps({name:trial(mode,12,service,p) for name,mode,service,p in [
        ("closed_2","closed",3,2),("open_period_2","open",3,2),
        ("closed_2_slow","closed",4,2),("open_period_2_slow","open",4,2)]},indent=2))
