from fractions import Fraction as Q
from json import loads
from pathlib import Path


def steps(points,records):
    return tuple(points[j]-points[i]-z for i,j,z in records)


def squared(values):
    return sum(x*x for x in values)


def independent_inputs(spec):
    return (tuple((r["i"],r["j"], Q(r["distance"],1_000_000)) for r in spec["training"]),
            tuple((r["i"],r["j"], Q(r["distance"])) for r in spec["holdout_reference_m"]))


def main():
    spec=loads(Path(__file__).with_name("N099-replay.json").read_text(encoding="utf-8"))
    train,holdout=independent_inputs(spec)
    assert tuple(t[2] for t in train)==(2,2,5)
    assert tuple(t[2] for t in holdout)==(2,2,4)
    assert spec["relative_distance_unit"]=="um"
    assert spec["training"][1]["start_us"]-100==1000*spec["node_time_ms"][1]
    print("PASS raw fixture gives independent unit and time check")
    conflict=train[2][2]-train[0][2]-train[1][2]
    gap=conflict/3
    fit=(Q(0),train[0][2]+gap,train[0][2]+train[1][2]+2*gap)
    r=steps(fit,train)
    assert r==(gap,gap,-gap) and gap==Q(1,3)
    assert fit==(0,Q(7,3),Q(14,3))
    for trial in ((0,2,4),(1,3,5),(0,-2,1),(0,10,20),fit):
        a,b,c=steps(trial,train)
        assert a+b-c==conflict and (a*a+b*b+c*c)*3>=conflict*conflict
    assert squared(r)/2==Q(1,6)
    print("PASS independent cycle lower bound and attained numeric certificate")
    h=steps(fit,holdout)
    mae=sum(map(abs,h))/len(h)
    assert h==(Q(1,3),Q(1,3),Q(2,3)) and mae==Q(4,9)
    assert mae<=Q(spec["holdout_mae_limit_m"])<max(map(abs,h))
    print("PASS mean gate passes but per-edge gate at the same threshold would fail")
    changed=tuple(x+7 for x in fit)
    assert changed!=fit and steps(changed,train)==r and steps(changed,holdout)==h
    partial=(fit[0],fit[1]+7,fit[2]+7)
    assert steps(partial,train)!=r
    print("PASS geometric gauge uses a common shift, not an arbitrary partial movement")
    broken=((0,1,Q(2)),)
    for p in ((0,2,0),(0,2,100)):
        assert steps(p,broken)==(0,)
    bad_holdout=(*holdout[:2],(0,2,Q(0)))
    assert sum(map(abs,steps(fit,bad_holdout)))/3==Q(16,9)
    assert steps(fit,train)==r
    print("PASS disconnected node and failed holdout are distinct counterexamples")
    # Cross-frame re-use: equality of durations cannot prove absolute clock alignment.
    stamps=spec["training"][0]
    expected=(spec["node_time_ms"][0]*1000,spec["node_time_ms"][1]*1000)
    real=(stamps["start_us"]-100,stamps["end_us"]-100)
    wrong=tuple(t+10_000 for t in real)
    assert real==expected and wrong[1]-wrong[0]==real[1]-real[0]
    assert abs(wrong[0]-expected[0])>spec["max_timestamp_skew_us"]
    assert {x["id"] for x in spec["training"]}.isdisjoint(
        {x["id"] for x in spec["holdout_reference_m"]})
    print("PASS clear untested boundary: duration and distinct labels do not verify a real clock or source")


if __name__=="__main__":
    main()

