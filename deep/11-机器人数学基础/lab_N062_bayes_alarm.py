"""Exact offline Bayes classroom for a fictional missing-frame alert."""
from fractions import Fraction as F

def given(joint,condition):
    if condition<=0:
        raise ValueError("conditioning event must be positive")
    return F(joint)/condition

def table(n,fault):
    assert 0<=fault<=n and fault%10==0 and (n-fault)%20==0
    return fault*9//10,fault//10,(n-fault)//20,(n-fault)*19//20

def bayes(prior,sensitivity,fp):
    alarm=sensitivity*prior+fp*(1-prior)
    return given(sensitivity*prior,alarm)

def run():
    low,high=table(10000,100),table(10000,2000)
    assert low==(90,10,495,9405)
    assert high==(1800,200,400,7600)
    print("PASS independent complete confusion tables")
    for row,pi,expect in [(low,F(1,100),F(2,13)),(high,F(1,5),F(9,11))]:
        tp,fn,fp,tn=row
        assert sum(row)==10000
        assert given(tp,tp+fn)==F(9,10) and given(fp,fp+tn)==F(1,20)
        assert given(tp,tp+fp)==expect==bayes(pi,F(9,10),F(1,20))
        print(f"prior={pi} posterior_alarm={expect} alarm_rate={F(tp+fp,10000)}")
    print("PASS same detector, radically different posteriors")
    for row,expect in [(low,F(2,1883)),(high,F(1,39))]:
        tp,fn,fp,tn=row
        assert given(fn,fn+tn)==expect
        assert given(tp+fp,10000)*given(tp,tp+fp)+given(fn+tn,10000)*expect==given(tp+fn,10000)
    print("PASS no-alert posterior remains nonzero and total-probability check")
    lr=F(9,10)/F(1,20)
    p=F(1,100)
    assert lr==18 and (lr*p/(1-p))/(1+lr*p/(1-p))==F(2,13)
    assert bayes(F(1,19),F(9,10),F(1,20))==F(1,2)
    print("PASS exact likelihood-ratio odds and base-rate break-even threshold")
    duplicate=bayes(p,F(9,10),F(1,20))
    independent=bayes(p,F(9,10)**2,F(1,20)**2)
    assert duplicate==F(2,13)!=independent==F(36,47)
    marginal=p*F(9,10)+(1-p)*F(1,20)
    joint=p*F(9,10)**2+(1-p)*F(1,20)**2
    assert joint-marginal*marginal==p*(1-p)*(F(9,10)-F(1,20))**2>0
    print("PASS duplicate evidence cannot be counted twice")
    try:bayes(p,F(0),F(0))
    except ValueError:pass
    else:raise AssertionError("undefined conditioning accepted")
    assert bayes(p,F(3,5),F(3,5))==p
    print("PASS zero alert cannot be conditioned on; noninformative alert leaves prior")
if __name__=="__main__":
    run()

