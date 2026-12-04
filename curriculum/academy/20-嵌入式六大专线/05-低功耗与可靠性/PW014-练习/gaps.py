"""Paper-only union, complement and break-even calculations on synthetic windows."""
def opportunities(window, busy, fixed=5, crossover=10, shallow=4, deep=1, transition=35):
    if type(window) is not int or window<=0: raise ValueError("window")
    if any(type(x) is not int or x<0 for x in (fixed,crossover,shallow,deep,transition)):
        raise ValueError("cost")
    edges=[]
    for lo,hi in busy:
        if type(lo) is not int or type(hi) is not int or not 0<=lo<hi<=window:
            raise ValueError("interval")
        edges.append((lo,hi))
    cursor=0
    gaps=[]
    for lo,hi in sorted(edges):
        if lo>cursor:gaps.append((cursor,lo))
        cursor=max(cursor,hi)
    if cursor<window:gaps.append((cursor,window))
    eligible=[(a,b) for a,b in gaps if b-a>=fixed and b-a>crossover and shallow*(b-a)>transition+deep*(b-a-fixed)]
    save=sum(shallow*(b-a)-transition-deep*(b-a-fixed) for a,b in eligible)
    return gaps,eligible,save
if __name__=="__main__":
    compact=[(0,50)]
    scattered=[(i,i+5) for i in range(0,100,10)]
    assert opportunities(100,compact)==([(50,100)],[(50,100)],120)
    g,e,s=opportunities(100,scattered)
    assert sum(b-a for a,b in g)==50 and not e and s==0
    assert opportunities(30,[(0,9),(5,18),(18,20)])==([(20,30)],[],0)
    assert opportunities(16,[])==([(0,16)],[(0,16)],18)
    assert opportunities(9,[])==([(0,9)],[],0)
    assert opportunities(100,[(0,100)])==([],[],0)
    for w,b in [(0,[]),(11,[(1,1)]),(11,[(0,12)]),(11,[(True,7)])]:
        try: opportunities(w,b)
        except ValueError: pass
        else: raise AssertionError("invalid observed interval accepted")
    print("equal 50ms aggregate idle; usable savings:",120,s)
