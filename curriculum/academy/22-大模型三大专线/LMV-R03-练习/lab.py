def project(a, b, rate, count):
    if not (0 <= a <= b <= 1_000_000 and 1 <= rate <= 1_000_000 and 0 <= count <= 1_000_000) or b*rate > count*1000:
        raise ValueError("invalid interval")
    return (a*rate+999)//1000, (b*rate+999)//1000

def oracle(a,b,rate,count):
    keep=[n for n in range(count) if a*rate <= n*1000 < b*rate]
    return keep

for a,b,r,n,truth in [(17,41,44100,4410,(750,1809)),(1,2,8000,80,(8,16)),
                       (1,2,100,10,(1,1)),(0,100,44100,4410,(0,4410)),
                       (22,22,44100,4410,(971,971)),(0,0,8000,0,(0,0)),
                       (11,37,22050,2205,(243,816)),(1,2,1500,15,(2,3))]:
    span=project(a,b,r,n)
    if span!=truth or list(range(*span))!=oracle(a,b,r,n):
        raise ArithmeticError((a,b,span,truth))
    print(*span)
for args in [(-1,1,8000,80),(2,1,8000,80),(0,11,8000,80),(0,1,0,80),(0,1,1,1000001),(0,1,8000,-1),(1,1,8000,0)]:
    try:
        project(*args)
    except ValueError:
        print("rejected")
    else:
        raise ArithmeticError(args)

if project(17,23,44100,4410)[1] != project(23,41,44100,4410)[0]:
    raise ArithmeticError("join")
lo, hi = project(17,41,44100,4410)
if lo == 17*44100//1000 or hi == 41*44100//1000:
    raise ArithmeticError("floor control")
print("ok join")
print("ok floor-control")
