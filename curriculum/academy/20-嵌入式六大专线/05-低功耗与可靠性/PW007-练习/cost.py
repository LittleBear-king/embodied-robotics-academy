"""Synthetic, same-boundary accounting; paired assignment is not device measurement."""
def compare(base, with_task, completed):
    if not base or len(base)!=len(with_task) or type(completed) is not int or completed<=0:
        raise ValueError("unpaired or no comparable output")
    if any(type(x) is not int or x<0 for row in (base,with_task) for x in row):
        raise ValueError("invalid energy")
    from fractions import Fraction
    fixed=sum(base)
    total=sum(with_task)
    return fixed,total,total-fixed,Fraction(total-fixed,completed)
if __name__=="__main__":
    assert compare([115,120,125],[150,162,178],3)==(360,490,130,__import__('fractions').Fraction(130,3))
    assert compare([100],[90],1)==(100,90,-10,-10)
    assert compare([100,100],[140,140],2)==(200,280,80,40)
    for x in [([],[],1),([1],[1,2],1),([2],[3],0),([2],[True],1),([2],[-1],1)]:
        try: compare(*x)
        except ValueError: pass
        else: raise AssertionError("invalid unpaired comparison")
    print(compare([115,120,125],[150,162,178],3))
