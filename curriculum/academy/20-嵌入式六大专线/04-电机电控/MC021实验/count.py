"""Inert counter trace. Never generates external signals or targets a device."""
def trace(top, compare, kind, periods=1):
    if type(top) is not int or top<2 or type(compare) is not int or not 0<=compare<=top:
        raise ValueError("invalid toy counter")
    if kind=='edge':
        seq=list(range(top))
    elif kind=='center':
        seq=list(range(top))+list(range(top,0,-1))
    else:
        raise ValueError("invalid model")
    if type(periods) is not int or periods<1: raise ValueError("invalid number of periods")
    return [(t,p,p<compare) for t,p in enumerate(seq*periods)]
if __name__=='__main__':
    for kind in ('edge','center'): print(kind,trace(4,2,kind))
