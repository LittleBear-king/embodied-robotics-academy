"""Offline Euler/RK2 time-stepping and independent exact solution witnesses."""
from math import exp,isclose,log2

def rhs(t,y):return t-y
def truth(t):return t-1+2*exp(-t)
def euler(fun,t,y,h):return y+h*fun(t,y)
def midpoint(fun,t,y,h):
    k1=fun(t,y)
    return y+h*fun(t+h/2,y+h*k1/2)
def integrate(step,fun,y0,T,n):
    h=T/n
    y=y0
    for k in range(n):
        y=step(fun,k*h,y,h)
    return y

def run():
    assert truth(0)==1
    for h in [1/16,1/32,1/64]:
        for fn,factor in [(euler,1-h),(midpoint,1-h+h*h/2)]:
            val=fn(rhs,0,1,h)
            assert isclose(val-h+1,2*factor,abs_tol=1e-15)
    print("PASS affine transformation and independent exact one-step factors")
    for fn,order,sign in [(euler,1,-1),(midpoint,2,1)]:
        es=[]
        for n in [8,16,32,64,128]:
            h=1/n
            estimate=integrate(fn,rhs,1,1,n)
            factor=1-h if order==1 else 1-h+h*h/2
            assert isclose(estimate,2*factor**n,abs_tol=1e-14)
            err=estimate-truth(1)
            assert err*sign>0
            es.append(abs(err))
            print(f"method={fn.__name__} n={n:3d} h={h:.7f} signed={err:+.9g}")
        p=log2(es[-2]/es[-1])
        assert abs(p-order)<.03
    print("PASS first- and second-order global error on fixed terminal time")
    for fn,order in [(euler,2),(midpoint,3)]:
        hs=[.125,.0625,.03125,.015625]
        local=[abs(fn(rhs,0,1,h)-truth(h)) for h in hs]
        assert abs(log2(local[-2]/local[-1])-order)<.02
    print("PASS local truncation order differs by one from global")
    fun=lambda t,y:t
    wrong=lambda function,t,y,h:y+h*function(t,y+h*function(t,y)/2)
    for n in [4,8,16]:
        assert midpoint(fun,0,0,1/n)==(1/n)**2/2
        assert integrate(midpoint,fun,0,1,n)==.5
        assert integrate(wrong,fun,0,1,n)==integrate(euler,fun,0,1,n)!=.5
    print("PASS state and time must both advance at intermediate stage")
    assert abs(euler(lambda t,y:-y,0,1,3))>1
    assert abs(midpoint(lambda t,y:-y,0,1,3))>1
    assert exp(-3)<1
    assert midpoint(lambda t,y:-y,0,1,1.5)>0>euler(lambda t,y:-y,0,1,1.5)
    print("PASS continuous decay is not permission for coarse explicit stepping")
    for fn in [euler,midpoint]:
        direct=integrate(fn,rhs,1,1,16)
        path=integrate(fn,rhs,1,1/2,8)
        restarted_wrong=integrate(fn,rhs,path,1/2,8)
        assert restarted_wrong<direct
        for k in range(8,16):
            path=fn(rhs,k/16,path,1/16)
        assert direct==path
    print("PASS restart carries both state and absolute time")
if __name__=="__main__":
    run()

