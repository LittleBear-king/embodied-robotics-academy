from copy import deepcopy
from fractions import Fraction as Q
from json import loads
from pathlib import Path


def normal(row,rhs):
    rows=list(zip(*row))
    aa,ab=(sum(a*b for a,b in zip(rows[0],c)) for c in rows)
    bb=sum(a*a for a in rows[1])
    u,v=(sum(a*b for a,b in zip(c,rhs)) for c in rows)
    determinant=aa*bb-ab*ab
    if determinant==0:
        raise ValueError("unobservable anchored graph")
    return (Q(0),(bb*u-ab*v)/determinant,(aa*v-ab*u)/determinant)


def alignment(spec):
    timeline=spec["node_time_ms"]
    if timeline!=[0,1000,2000]:  # fixed fixture's preregistered grid
        raise ValueError("unexpected timeline")
    if spec["relative_distance_unit"]!="um":
        raise ValueError("unexpected unit")
    accepted=[]
    ids=set()
    for e in spec["training"]:
        if e["id"] in ids:
            raise ValueError("duplicate source id")
        ids.add(e["id"])
        i,j=e["i"],e["j"]
        if not 0<=i<j<len(timeline):
            raise ValueError("invalid or unordered endpoints")
        for index,stamp in ((i,e["start_us"]),(j,e["end_us"])):
            corrected=stamp-spec["transport_offset_us"]
            if abs(corrected-1000*timeline[index])>spec["max_timestamp_skew_us"]:
                raise ValueError("timestamp outside fixed tolerance")
        accepted.append((i,j,Q(e["distance"],1_000_000)))
    return accepted,ids


def estimate(edges):
    # Only anchored relative rows; this function has no validation-data parameter.
    rows=[[int(j==k)-int(i==k) for k in (1,2)] for i,j,_ in edges]
    fit=normal(rows,[z for _,_,z in edges])
    return fit,tuple(fit[j]-fit[i]-z for i,j,z in edges)


def validate(fit,ids,examples,limit):
    other=[e["id"] for e in examples]
    if not other or len(set(other))!=len(other) or ids.intersection(other):
        raise ValueError("holdout is empty, duplicated, or overlaps training")
    diffs=tuple(fit[e["j"]]-fit[e["i"]]-Q(e["distance"]) for e in examples)
    mae=sum(map(abs,diffs))/len(diffs)
    return (mae<=limit,mae,diffs)


def expect_failure(call,match):
    try:
        call()
    except ValueError as exc:
        assert match in str(exc)
        return
    raise AssertionError(f"expected rejection: {match}")


def main():
    path=Path(__file__).with_name("N099-replay.json")
    spec=loads(path.read_text(encoding="utf-8"))
    edges,ids=alignment(spec)
    assert edges==[(0,1,2),(1,2,2),(0,2,5)]
    assert 1000100-spec["transport_offset_us"]==1_000_000
    bad=deepcopy(spec)
    bad["training"][2]["end_us"]-=10_000
    expect_failure(lambda:alignment(bad),"timestamp")
    bad=deepcopy(spec)
    bad["relative_distance_unit"]="mm"
    expect_failure(lambda:alignment(bad),"unit")
    print("PASS timestamp reconciliation, independently fixed units and invalid-row rejection")
    fit,r=estimate(edges)
    assert fit==(0,Q(7,3),Q(14,3)) and r==(Q(1,3),Q(1,3),Q(-1,3))
    assert r[0]+r[1]-r[2]==1 and sum(x*x for x in r)/2==Q(1,6)
    print("PASS separately derived anchored graph optimum and inconsistent-cycle residual")
    expect_failure(lambda:estimate([(0,1,2)]),"unobservable")
    assert tuple((fit[j]+7)-(fit[i]+7)-z for i,j,z in edges)==r
    print("PASS relative replay is unchanged by gauge, and disconnected graph is rejected")
    observations=spec["holdout_reference_m"]
    limit=Q(spec["holdout_mae_limit_m"])
    assert validate(fit,ids,observations,limit)==(True,Q(4,9),(Q(1,3),Q(1,3),Q(2,3)))
    assert sum(map(abs,r))/len(r)==Q(1,3)
    print("PASS evaluation uses independent holdout and distinguishes training error from holdout MAE")
    wrong=deepcopy(observations)
    wrong[-1]["distance"]="0"
    assert estimate(edges)[0]==fit
    assert validate(fit,ids,wrong,limit)[:2]==(False,Q(16,9))
    print("PASS deliberately wrong holdout forces refusal without altering training")
    copies=deepcopy(observations)
    copies[0]["id"]="odo01"
    expect_failure(lambda:validate(fit,ids,copies,limit),"overlaps")
    replay_edges,replay_ids=alignment(loads(path.read_text(encoding="utf-8")))
    assert (replay_edges,replay_ids)==(edges,ids) and estimate(replay_edges)==(fit,r)
    print("PASS source-overlap rejection and exact replay from unchanged fixture")


if __name__=="__main__":
    main()

