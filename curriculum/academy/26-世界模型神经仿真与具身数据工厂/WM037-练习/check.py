from fractions import Fraction as Q

def convolution(a,b):
    out=[Q(0)]*(len(a)+len(b)-1)
    for i,u in enumerate(a):
        for j,v in enumerate(b):
            out[i+j]+=u*v
    return out

def poly(n):
    c=[Q(0)]
    for _ in range(n):
        c=[x/4 for x in convolution(c,c)]
        if len(c)==1:
            c.append(Q(0))
        c[1]+=1
    return convolution(c,c)

def evaluate(c,x):
    return sum(a*x**i for i,a in enumerate(c))

def tangent(n,x):
    s,d=Q(0),Q(0)
    for _ in range(n):
        s,d=s*s/4+x,s*d/2+1
    return s*s,2*s*d

def slope(fun,x,h):
    return (fun(x+h)-fun(x-h))/(2*h)

def need(ok,msg):
    if not ok:
        raise RuntimeError(msg)

cases=0
for n in range(5):
    c=poly(n)
    for k in range(-4,5):
        x=Q(k,8)
        derivative=[i*v for i,v in enumerate(c) if i]
        need(tangent(n,x)==(evaluate(c,x),evaluate(derivative,x)),'two exact derivative routes')
        cases+=1
x=Q(1,2)
c=poly(3)
value,d=tangent(3,x)
errors=[slope(lambda u:evaluate(c,u),x,h)-d for h in (Q(1,4),Q(1,8),Q(1,16))]
need(errors[0]>errors[1]>errors[2]>0,'finite-difference convergence')
need(tangent(3,Q(0))==(0,0) and tangent(3,Q(1,8))[0]>0,'zero slope not constant')
cut=lambda z:min(z,Q(1))
need((cut(1)-cut(Q(7,8)))/Q(1,8)==1 and
     (cut(Q(9,8))-cut(1))/Q(1,8)==0 and slope(cut,Q(1),Q(1,8))==Q(1,2),
     'cusp central derivative is spurious')
# A real-looking but wrong recurrence omits propagation of yesterday's dependence.
s=Q(0)
for _ in range(3):
    s=s*s/4+x
need(2*s!=d,'detaching intermediate state changes derivative')
for n in range(6):
    a=Q(1,2)
    t=Q(0)
    for _ in range(n):
        t=a*t+1
    need(t==(1-a**n)/(1-a),'geometric sum')
print('exact value / slope:',value,d)
print('derivative route comparisons:',cases)
print('cusp left / right / symmetric:',1,0,Q(1,2))

def from_back(n,x):
    pages=[Q(0)]
    for _ in range(n):
        pages.append(pages[-1]**2/4+x)
    lam=2*pages[-1]
    total=Q(0)
    for s in reversed(pages[:-1]):
        total+=lam
        lam*=s/2
    return pages[-1]**2,total

for n in range(5):
    for k in range(-4,5):
        x=Q(k,8)
        need(from_back(n,x)==tangent(n,x),'reverse and forward agree')
print('reverse contribution comparisons:',45)

def second(n,x):
    s,d,e=Q(0),Q(0),Q(0)
    for _ in range(n):
        s,d,e=s*s/4+x,s*d/2+1,d*d/2+s*e/2
    return 2*d*d+2*s*e
for n in range(5):
    c=poly(n)
    dd=[i*(i-1)*v for i,v in enumerate(c) if i>=2]
    for k in range(-4,5):
        x=Q(k,8)
        need(second(n,x)==evaluate(dd,x),'second derivative independent coefficients')
need(second(3,Q(0))==2,'local flatness is not constant')
print('second derivative comparisons:',45)
