"""Exact synthetic current-trace metrics, with no device or permissible limits."""
from fractions import Fraction
def profile(data, width):
    if type(width) is not int or not data or not 1<=width<=len(data):
        raise ValueError("invalid observation window")
    if any(type(x) is not int or x<0 for x in data):
        raise ValueError("invalid or missing observation")
    trunk=[0]
    for i in data: trunk.append(trunk[-1]+i)
    return (Fraction(trunk[-1],len(data)),max(data),
            max(Fraction(trunk[j+width]-trunk[j],width) for j in range(len(data)-width+1)))
if __name__=="__main__":
    spike=[90]*10+[10]*90
    flat=[18]*100
    scattered=([90]+[10]*9)*10
    assert profile(spike,10)==(18,90,90)
    assert profile(flat,10)==(18,18,18)
    assert profile(scattered,10)==(18,90,18)
    assert profile(spike,20)==(18,90,50)
    assert profile(spike,100)==(18,90,18)
    assert profile(spike[10::10],1)==(10,10,10)
    for data,w in [(spike,0),(spike,101),([10,None],1),([10,-1],1),([],1)]:
        try: profile(data,w)
        except ValueError: pass
        else: raise AssertionError("malformed observation admitted")
    print(profile(spike,10),profile(flat,10),profile(scattered,10))
