from fractions import Fraction as F
from itertools import combinations

def mean(xs):
    xs=list(xs)
    if not xs:
        raise ValueError("empty sample")
    return F(sum(xs),len(xs))

def phase_frames(n,k):
    if not 0<k<=n or n%k:
        raise ValueError("fixture expects complete periods")
    return [tuple(range(phase,n,k)) for phase in range(k)]

def distribution(frames, indices):
    wanted=set(indices)
    return F(sum(wanted<=set(f) for f in frames),len(frames))

def estimator(values,sample,pi):
    if len(pi)!=len(values) or min(pi)<=0:
        raise ValueError("missing positive inclusion")
    return sum((F(values[i])/pi[i] for i in sample),F(0))/len(values)

def expect(label, got, want):
    if got != want:
        raise AssertionError(f"{label}: {got!r} != {want!r}")
    print(f"{label}: {got}")

def run():
    values=[0,0,0,12]*4
    frames=phase_frames(16,4)
    outcomes=[mean(values[i] for i in f) for f in frames]
    expect("finite population",mean(values),3)
    expect("fixed phases",outcomes,[0,0,0,12])
    expect("uniform random phase expectation",mean(outcomes),3)
    expect("uniform random phase variance",mean((x-3)**2 for x in outcomes),27)
    expect("more periods do not fix fixed phase",mean(([0,0,0,12]*12)[::4]),0)
    expect("equal marginal inclusion",(distribution(frames,[0]),distribution(frames,[3])),(F(1,4),F(1,4)))
    expect("unequal pair inclusion",(distribution(frames,[0,4]),distribution(frames,[0,1])),(F(1,4),0))
    all_fours=list(combinations(range(16),4))
    expect("simple random sample exhaustive expectation",
           mean(mean(values[i] for i in f) for f in all_fours),3)
    expect("srs pair probability",distribution(all_fours,[0,1]),F(1,20))
    srs_means=[mean(values[i] for i in f) for f in all_fours]
    expect("srs variance compared to phase variance",mean((x-3)**2 for x in srs_means),F(27,5))
    finite=[0,0,4,8]
    tickets=[(0,),(1,),(2,),(2,),(3,),(3,),(3,),(3,)]
    pi=[distribution(tickets,[i]) for i in range(4)]
    expect("unequal inclusion",tuple(pi),(F(1,8),F(1,8),F(1,4),F(1,2)))
    expect("raw one-row average biased",mean(finite[f[0]] for f in tickets),5)
    self_normalized=[sum(F(finite[i])/pi[i] for i in s)/sum(1/pi[i] for i in s) for s in tickets]
    expect("normalizing single observation cancels design weights",mean(self_normalized),5)
    exact=[estimator(finite,f,pi) for f in tickets]
    expect("known unequal-probability inverse weight",mean(exact),mean(finite))
    direct=sum(p*(F(y)/p/4) for y,p in zip(finite,pi))
    expect("enumeration agrees with expectation algebra",mean(exact),direct)
    try:
        estimator(finite,[0],[F(1,3),F(1,3),F(1,3),0])
    except ValueError as exc:
        expect("zero inclusion cannot be reweighted",str(exc),"missing positive inclusion")
    else:
        raise AssertionError("zero probability treated as correctible")

if __name__ == "__main__":
    run()
