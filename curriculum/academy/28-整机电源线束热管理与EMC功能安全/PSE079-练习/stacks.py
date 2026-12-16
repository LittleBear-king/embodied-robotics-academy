from collections import Counter
from itertools import product


def check(n,k):
    if type(n) is not int or type(k) is not int or not 0<=n<=5 or not 0<=k<=4:
        raise ValueError("out of this fictional exercise's box")


def samples(n,k):
    check(n,k)
    return Counter(map(sum,product(range(k+1),repeat=n)))


def coefficients(n,k):
    check(n,k)
    coeff=[1]
    for _ in range(n):
        out=[0]*(len(coeff)+k)
        for i,x in enumerate(coeff):
            for j in range(k+1):
                out[i+j]+=x
        coeff=out
    return Counter({i:v for i,v in enumerate(coeff)})


def require(condition,label):
    if not condition:
        raise RuntimeError(label)


def main():
    require(samples(4,2)=={0:1,1:4,2:10,3:16,4:19,5:16,6:10,7:4,8:1},"main example")
    require(samples(0,2)=={0:1},"no slots")
    require(samples(5,0)=={0:1},"one symbol")
    require(samples(2,1)=={0:1,1:2,2:1},"small example")
    require(sum(v for k,v in samples(4,2).items() if k>=5)==31,"upper tail count")
    count=0
    for n,k in product(range(6),range(5)):
        a=samples(n,k)
        require(a==coefficients(n,k),"dual exact histogram")
        require(sum(a.values())==(k+1)**n,"denominator")
        require(all(a[t]==a[n*k-t] for t in a),"mirror")
        require(2*sum(t*v for t,v in a.items())==n*k*sum(a.values()),"centering")
        count+=1
    for bad in [(-1,1),(6,1),(1,5),(1,True)]:
        for f in (samples,coefficients):
            try:
                f(*bad)
            except ValueError:
                pass
            else:
                raise RuntimeError("outside fictional domain")
    print(f"PSE079 fictional contracts={count} main ordered ribbons=81")
    print("worked=5 malformed=4 main upper tail count=31 full histogram")


if __name__ == "__main__":
    main()
